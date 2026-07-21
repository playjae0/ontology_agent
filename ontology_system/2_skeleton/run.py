# -*- coding: utf-8 -*-
"""[2단계 엔트리포인트] 시드 → parsed JSON 인입(Mode A/B) → 리포트 → 저장
데모(USE_MOCK=1, 기본): parsed/DEMO1·DEMO2 샘플로 동작. 실물: 사내 parsed JSON 경로로.
"""
import sys, os, glob
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("common", "2_skeleton"):
    sys.path.insert(0, os.path.join(_ROOT, _p))

import config
from skeleton import Skeleton
from seed import seed_process_tree, PROCESS_TREE
from ingest_parsed import ingest_parsed
from viz import report, print_subgraph


def main():
    sk = Skeleton()
    seed_process_tree(sk)                       # Tier1: 사람이 정한 골격
    n_proc = sum(1 for n in sk.nodes.values() if n.category == "Process")
    print(f"[시드] 대공정={list(PROCESS_TREE.keys())}  Process 노드 {n_proc}개(전 계층)  "
          f"(unit/인자=0, USE_MOCK={config.USE_MOCK})")

    # parsed/ 의 샘플 인입 (실물: 원하는 parsed JSON들을 나열)
    for path in sorted(glob.glob(os.path.join(config.PARSED_DIR, "*.chunks.json"))):
        ingest_parsed(sk, path)

    report(sk)
    print_subgraph(sk, "노칭")

    sk.save(config.SKELETON_PATH)
    print(f"\n[저장] {config.SKELETON_PATH}")


if __name__ == "__main__":
    main()
