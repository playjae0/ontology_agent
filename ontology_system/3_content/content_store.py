# -*- coding: utf-8 -*-
"""콘텐츠 저장소 — 청크(C 카운터) + describes 엣지. 뼈대와 물리적 분리(contents.json).
의존 방향: 콘텐츠 → 뼈대 (단방향. 뼈대는 콘텐츠를 모름. 코어 무수정).

쓰기 규칙(층 분리의 집행):
  - 뼈대 노드 생성 없음 (이 모듈엔 그런 기능 자체가 없음)
  - describes 대상은 Process/Unit/Property만 (화이트리스트)
  - 링킹 0건 청크도 저장 (linked=False, 데이터 보존 + 리뷰 신호)
  - 문서 개정 → reingest_doc(doc_id): 그 문서의 청크·엣지 통째 삭제 후 재인입
"""
import json
import config

ALLOWED_DESCRIBES_TARGETS = {"Process", "Unit", "Property"}


class ContentStore:
    def __init__(self):
        self.chunks = {}          # cid -> {doc_id, text, section, meta, linked}
        self.describes = []       # {source: cid, target: node_id}
        self._c = 0

    def mint(self):
        self._c += 1
        return f"C{self._c:04d}"

    def add_chunk(self, doc_id, text, section="", meta=None) -> str:
        cid = self.mint()
        self.chunks[cid] = {"doc_id": doc_id, "text": text, "section": section,
                            "meta": meta or {}, "linked": False}
        return cid

    def add_describes(self, cid, node) -> bool:
        """node: 뼈대 Node 객체. 화이트리스트 검사 + 중복 방지. 성공 시 linked=True."""
        if node.category not in ALLOWED_DESCRIBES_TARGETS:
            return False
        for e in self.describes:
            if e["source"] == cid and e["target"] == node.id:
                return True
        self.describes.append({"source": cid, "target": node.id})
        self.chunks[cid]["linked"] = True
        return True

    def chunks_for_node(self, node_id) -> list:
        """describes 역추적 — 검색(D-2)의 3단계가 쓸 기본 연산."""
        return [e["source"] for e in self.describes if e["target"] == node_id]

    def reingest_doc(self, doc_id):
        drop = [cid for cid, c in self.chunks.items() if c["doc_id"] == doc_id]
        for cid in drop:
            del self.chunks[cid]
        self.describes = [e for e in self.describes if e["source"] not in drop]
        return len(drop)

    def stats(self):
        linked = sum(1 for c in self.chunks.values() if c["linked"])
        return {"chunks": len(self.chunks), "linked": linked,
                "unlinked": len(self.chunks) - linked, "describes": len(self.describes)}

    def save(self, path=config.CONTENTS_PATH):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"chunks": self.chunks, "describes": self.describes,
                       "_c": self._c}, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path=config.CONTENTS_PATH):
        st = cls()
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            st.chunks = d["chunks"]; st.describes = d["describes"]; st._c = d["_c"]
        except FileNotFoundError:
            pass                                   # 첫 실행: 빈 저장소
        return st
