# -*- coding: utf-8 -*-
"""[2단계] parsed JSON → Mode A(설비) → 승인 → Mode B(인자)  (파일 계약 소비자)

기존 modes/review 함수를 '그대로' 사용한다. 파싱은 이 단계에 없다 — parsed/*.chunks.json만 먹는다.
단독 실행:  python ingest_parsed.py ../parsed/DEMO1.chunks.json
"""
import sys, os, json
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("common", "2_skeleton"):
    sys.path.insert(0, os.path.join(_ROOT, _p))

import config
from modes import mode_build_units, mode_extract_factors
from review import approve


def load_parsed(parsed_path: str):
    with open(parsed_path, encoding="utf-8") as f:
        d = json.load(f)
    doc = "\n".join(c["text"] for c in d["chunks"])   # Mode A/B는 통텍스트 소비
    return d["doc_id"], doc


def ingest_parsed(sk, parsed_path, auto=True, review=None):
    review = review if review is not None else []
    doc_id, doc = load_parsed(parsed_path)
    print(f"\n■ {doc_id} 인입 (parsed: {os.path.basename(parsed_path)})")

    qA = []
    mode_build_units(sk, doc, doc_id, qA)
    print(f"  [Mode A 설비] 신규/보류 {len(qA)}건"
          + ("" if qA else "  (전부 기존과 매칭→동의어 누적)"))
    if auto:
        for it in qA:
            print("    ✓", approve(sk, it))
    else:
        review.extend(qA)

    qB = []
    mode_extract_factors(sk, doc, doc_id, qB)
    print(f"  [Mode B 인자] 신규/보류 {len(qB)}건"
          + ("" if qB else "  (전부 기존과 매칭→동의어 누적)"))
    if auto:
        for it in qB:
            print("    ✓", approve(sk, it))
    else:
        review.extend(qB)

    return review


if __name__ == "__main__":
    from skeleton import Skeleton
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(0)
    sk = Skeleton.load(config.SKELETON_PATH)
    ingest_parsed(sk, sys.argv[1])
    sk.save(config.SKELETON_PATH)
    print(f"\n[저장] {config.SKELETON_PATH}")
