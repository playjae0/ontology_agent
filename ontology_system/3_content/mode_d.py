# -*- coding: utf-8 -*-
"""[3단계 엔트리포인트] Mode D — 청크를 뼈대에 describes로 연결 (콘텐츠층 인입)

쓰기 규칙: 뼈대 노드 생성 금지(resolve만). 동의어 누적만 허용(안전 쓰기).
미해소 mention → orphan_chunk_link 리뷰 (뼈대 반영은 사람 검토 → Mode A/B 경로로만).

사용:  python mode_d.py ../parsed/DEMO1.chunks.json
선행:  2단계(run.py 또는 ingest_parsed.py)로 뼈대가 먼저 만들어져 있어야 함.
"""
import sys, os, json
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("common", "2_skeleton", "3_content"):
    sys.path.insert(0, os.path.join(_ROOT, _p))

import config
from models import ReviewItem
from skeleton import Skeleton
from matching import resolve_or_capture          # 기존 매칭 그대로 재사용 (무수정)
from content_store import ContentStore
from extract_content import llm_chunk_mentions

_TRY_ORDER = {"Unit": ["Unit", "Process", "Property"],
              "Process": ["Process", "Unit", "Property"],
              "Property": ["Property", "Unit", "Process"]}


def _resolve_mention(sk, mention):
    """category_hint 우선으로 해소 시도. 성공 시 (node_id), 실패 시 None.
    resolve_or_capture는 매칭 성공 시 동의어를 누적한다(허용된 안전 쓰기)."""
    for cat in _TRY_ORDER.get(mention.get("category_hint"), ["Unit", "Process", "Property"]):
        nid = resolve_or_capture(sk, mention["surface"], cat)
        if nid:
            return nid
    return None


def ingest_content(sk, store, parsed_path, review):
    with open(parsed_path, encoding="utf-8") as f:
        d = json.load(f)
    doc_id = d["doc_id"]

    dropped = store.reingest_doc(doc_id)             # 재인입: 기존분 제거
    if dropped:
        print(f"  (재인입: 기존 청크 {dropped}건 제거)")

    names_by_cat = {}
    for n in sk.nodes.values():
        names_by_cat.setdefault(n.category, []).append(n.canonical_name)

    print(f"\n■ {doc_id} 콘텐츠 인입 (청크 {len(d['chunks'])}개)")
    for c in d["chunks"]:
        cid = store.add_chunk(doc_id, c["text"], c.get("section", ""), c.get("meta"))
        mentions = llm_chunk_mentions(c["text"], c.get("section", ""), names_by_cat)
        for m in mentions:
            nid = _resolve_mention(sk, m)
            if nid:
                store.add_describes(cid, sk.nodes[nid])
                print(f"  ✓ {cid} -describes-> {sk.nodes[nid].canonical_name}"
                      f" [{sk.nodes[nid].category}]  (표면형: {m['surface']})")
            else:
                review.append(ReviewItem("orphan_chunk_link", m["surface"],
                              m.get("category_hint", "?"), None,
                              reason="뼈대에 해소 안 됨 — 구멍 신호", doc_id=doc_id))
                print(f"  ⚠ {cid} 미해소: '{m['surface']}' → orphan_chunk_link 리뷰")
        if not store.chunks[cid]["linked"]:
            print(f"  · {cid} 링킹 0건 (linked=False로 보존)")
    return review


def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    sk = Skeleton.load(config.SKELETON_PATH)        # 뼈대: 읽기 (+동의어 누적만)
    store = ContentStore.load()
    review = []
    ingest_content(sk, store, sys.argv[1], review)

    store.save()
    sk.save(config.SKELETON_PATH)                    # 누적된 동의어 반영
    s = store.stats()
    print(f"\n[콘텐츠층] 청크 {s['chunks']} (linked {s['linked']} / unlinked {s['unlinked']})"
          f"  describes {s['describes']}")
    print(f"[리뷰 대기] orphan_chunk_link {len(review)}건")
    for it in review:
        print(f"   - '{it.surface}' ({it.category}) @{it.doc_id}: {it.reason}")
    print(f"[저장] {config.CONTENTS_PATH}")


if __name__ == "__main__":
    main()
