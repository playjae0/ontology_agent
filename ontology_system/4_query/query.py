# -*- coding: utf-8 -*-
"""[4단계 엔트리포인트] 질의(GraphRAG 검색) — 링킹 → 그래프 탐색 → 청크 수집 → LLM 답변

원칙:
  - 읽기 전용. 질문 속 표현을 alias로 누적하지 않는다 (사용자 입력은 비검증 — 사전 오염 방지).
  - 검색의 주력 = 동의어 사전(정확) + 관계 탐색. 임베딩은 사전 미스 시 폴백.
  - LLM은 그래프를 직접 읽지 않는다 — 이 모듈이 골라준 청크 원문만 본다.

사용:  python query.py "노칭 프레스 금형 관리 어떻게 해?"
선행:  2단계(뼈대) + 3단계(contents.json)가 만들어져 있어야 함.
"""
import sys, os, json
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("common", "2_skeleton", "3_content"):
    sys.path.insert(0, os.path.join(_ROOT, _p))

import config
from skeleton import Skeleton
from matching import match_entity                 # 판정만 재사용 (alias 누적 없음)
from content_store import ContentStore
from llm_client import llm_json

MAX_CHUNKS = 6        # LLM에 넣을 청크 상한 (과부하 방지)


# ── ① 엔티티 링킹 (읽기 전용) ──────────────────────────────────
def link_entities(sk, question):
    """질문 → 뼈대 노드 id 목록. 1) 사전 표면형 스캔(정확) 2) (실물) LLM 언급추출→매칭 폴백."""
    qn = question.replace(" ", "")
    hits = {}
    for surface, nid in sk.idx.items():           # 사전 스캔: alias가 일하는 곳
        if len(surface) >= 2 and surface.replace(" ", "") in qn:
            hits[nid] = max(hits.get(nid, 0), len(surface))   # 긴 표면형 우선
    if hits or config.USE_MOCK:
        return sorted(hits, key=lambda k: -hits[k])

    # 사전 미스 → LLM 언급 추출 후 후보매칭 (폴백, 읽기 전용: add_alias 안 함)
    sys_p = "질문에서 공정/설비/관리인자 개체 표현만 추출하라."
    usr = json.dumps({"question": question,
                      "instruction": '{"mentions":["..",".."]}'}, ensure_ascii=False)
    linked = []
    for m in llm_json(sys_p, usr).get("mentions", []):
        for cat in ("Unit", "Process", "Property"):
            cands = sk.find_candidates(m, cat)
            if cands:
                d = match_entity(m, cands, cat)
                if d["type"] == "match" and d.get("confidence", 0) >= config.MATCH_THRESHOLD:
                    linked.append(d["matched_id"]); break
    return linked


# ── ② 그래프 탐색 (관계로 범위 확장) ───────────────────────────
def expand_graph(sk, node_ids):
    """링킹된 노드의 이웃 수집: 자식(part_of), 인자(has_property), Property면 소유자."""
    ids = set(node_ids)
    for e in sk.edges:
        if e.relation == "part_of" and e.target in node_ids:
            ids.add(e.source)                      # 하위공정/설비
        if e.relation == "has_property" and e.source in node_ids:
            ids.add(e.target)                      # 그 개체의 인자
        if e.relation == "has_property" and e.target in node_ids:
            ids.add(e.source)                      # 인자의 소유 개체
    return ids


# ── ③ 청크 수집 (describes 역추적) ─────────────────────────────
def collect_chunks(store, direct_ids, expanded_ids):
    """직접 링킹 노드의 청크 우선, 확장 노드 청크 후순위. 중복 제거 + 상한."""
    ordered, seen = [], set()
    for tier in (direct_ids, expanded_ids - set(direct_ids)):
        for nid in tier:
            for cid in store.chunks_for_node(nid):
                if cid not in seen:
                    seen.add(cid); ordered.append(cid)
    return ordered[:MAX_CHUNKS]


# ── ④ LLM 답변 생성 ───────────────────────────────────────────
def answer(question, store, cids):
    blocks = []
    for cid in cids:
        c = store.chunks[cid]
        blocks.append(f"[{cid} | {c['doc_id']} | {c['section']}]\n{c['text']}")
    context = "\n\n".join(blocks)

    if config.USE_MOCK:
        return ("[MOCK 답변] (실물에선 LLM이 아래 청크로 답변 생성)\n\n--- 수집된 근거 ---\n"
                + context)

    sys_p = ("당신은 제조 공정 지식 어시스턴트다. 제공된 청크 원문에 근거해서만 답하라. "
             "근거에 없는 내용은 모른다고 말하라. 답변 끝에 사용한 출처([청크ID | 문서 | 섹션])를 표기하라.")
    usr = json.dumps({"question": question, "chunks": context,
                      "instruction": '{"answer":"...","sources":["C0001",".."]}'},
                     ensure_ascii=False)
    r = llm_json(sys_p, usr)
    return f"{r.get('answer','')}\n\n출처: {', '.join(r.get('sources', []))}"


# ── 파이프라인 ─────────────────────────────────────────────────
def query(question):
    sk = Skeleton.load(config.SKELETON_PATH)
    store = ContentStore.load()

    direct = link_entities(sk, question)
    if not direct:
        return "질문에서 뼈대 개체를 찾지 못했습니다. (사전 미등록 표현 — 동의어 보강 후보)"
    print(f"① 링킹: {[sk.nodes[i].canonical_name for i in direct]}")

    expanded = expand_graph(sk, direct)
    print(f"② 탐색: 관련 노드 {len(expanded)}개 "
          f"{[sk.nodes[i].canonical_name for i in expanded if i not in direct][:8]}")

    cids = collect_chunks(store, direct, expanded)
    print(f"③ 수집: 청크 {len(cids)}건 {cids}")
    if not cids:
        return "연결된 노드는 찾았으나 서술 청크가 없습니다. (콘텐츠층 미적재 영역)"

    print("④ 답변 생성:\n")
    return answer(question, store, cids)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
    else:
        print(query(" ".join(sys.argv[1:])))
