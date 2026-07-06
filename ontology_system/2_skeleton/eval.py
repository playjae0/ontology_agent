# -*- coding: utf-8 -*-
import sys as _s, os as _o
_R = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
for _p in ("common", "2_skeleton"):
    _s.path.insert(0, _o.path.join(_R, _p))
"""골든셋 평가 — '되는지'를 느낌이 아니라 숫자로 판정. 순수 추가(파이프라인 불간섭).

측정 지표
  1) Recall@k : find_candidates가 정답 노드를 상위 k 후보에 포함하는 비율 (임베딩/렉시컬 신뢰 관리)
  2) MRR      : 정답의 평균 역순위 (상위 노출 정도)
  3) 신규탐지 : '신규여야 함' 케이스를 실제로 신규로 판정하는 비율 (read-only, 부작용 없음)
  4) plateau  : 문서별 신규 엔티티율 수렴 → Phase1 완료 신호

★ 주의 ★ USE_MOCK=1이면 embed()가 해시라 Recall@k/MRR 숫자는 '무의미'(크래시 없이 도는지 스모크용).
         실제 판정은 USE_MOCK=0 + BGE-M3 + 실데이터 골든셋에서 한다.
"""
import json
import config
from skeleton import Skeleton
from matching import match_entity      # read-only 호출(별칭 누적 안 함)


def load_golden(path=config.GOLDEN_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def eval_recall_mrr(sk, golden, k=config.EVAL_K):
    cases = [g for g in golden["cases"]
             if g.get("expected_canonical") and "TODO" not in g["expected_canonical"]]
    hits, rr, details = 0, 0.0, []
    for g in cases:
        exp_id = sk.idx.get(g["expected_canonical"])
        if exp_id is None:
            details.append((g["surface"], "기대노드없음(골격확인)", 0)); continue
        cands = sk.find_candidates(g["surface"], g["category"], top_k=k)
        ids = [c.id for c in cands]
        rank = ids.index(exp_id) + 1 if exp_id in ids else 0
        if rank:
            hits += 1; rr += 1.0 / rank
        details.append((g["surface"], g["expected_canonical"], rank))
    n = len(details) or 1
    return {"recall@k": round(hits / n, 3), "mrr": round(rr / n, 3),
            "n": len(details), "k": k, "details": details}


def eval_new_detection(sk, golden, k=config.EVAL_K):
    """신규여야 하는 케이스가 실제로 신규로 판정되는지 (read-only)."""
    cases = [g for g in golden["cases"] if g.get("expected") == "NEW"]
    correct, details = 0, []
    for g in cases:
        nid = sk.idx.get(g["surface"])
        matched = nid if (nid and sk.nodes[nid].category == g["category"]) else None
        if matched is None:
            cands = sk.find_candidates(g["surface"], g["category"], top_k=k)
            if cands:
                d = match_entity(g["surface"], cands, g["category"])
                if d["type"] == "match" and d.get("confidence", 0) >= config.MATCH_THRESHOLD:
                    matched = d["matched_id"]
        ok = matched is None
        correct += ok
        details.append((g["surface"], "✓ 신규" if ok else f"✗ 오매칭→{sk.name(matched)}"))
    n = len(cases) or 1
    return {"new_accuracy": round(correct / n, 3), "n": len(cases), "details": details}


def detect_plateau(new_counts, window=3, thresh=1):
    return len(new_counts) >= window and all(c <= thresh for c in new_counts[-window:])


def main():
    if config.USE_MOCK:
        print("[경고] USE_MOCK=1 — 해시 임베딩이라 Recall@k/MRR 숫자는 무의미(스모크 테스트용).")
        print("       실제 판정은 USE_MOCK=0 + BGE-M3 + 실데이터 골든셋에서.\n")

    sk = Skeleton.load(config.GOLDEN_SKELETON)
    golden = load_golden()

    rm = eval_recall_mrr(sk, golden)
    print(f"[Recall@{rm['k']}] {rm['recall@k']}   [MRR] {rm['mrr']}   (매칭 케이스 {rm['n']}건)")
    for s, e, r in rm["details"]:
        print(f"   {s:16s} → 기대 '{e}'   rank={r if r else 'MISS'}")

    nd = eval_new_detection(sk, golden)
    print(f"\n[신규탐지 정확도] {nd['new_accuracy']}   (신규 케이스 {nd['n']}건)")
    for s, v in nd["details"]:
        print(f"   {s:16s} → {v}")

    ex = golden.get("doc_new_counts_example", [])
    if ex:
        flag = "수렴(Phase1 완료신호)" if detect_plateau(ex) else "미수렴"
        print(f"\n[plateau] new_counts={ex} → {flag}")


if __name__ == "__main__":
    main()
