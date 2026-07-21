# -*- coding: utf-8 -*-
"""모드 A(설비 구축) / B(인자 추출). 고아 가드 포함. skeleton/review는 인자로."""
from models import ReviewItem
from matching import resolve_or_capture, resolve_anchor
from extract import llm_units, llm_factors


def mode_build_units(sk, doc, doc_id, review):
    subs = [n.canonical_name for n in sk.nodes.values() if n.category == "Process"]
    for u in llm_units(doc, subs):
        proc_id = resolve_or_capture(sk, u["process_tag"], "Process") if u.get("process_tag") else None
        if proc_id is None:                                     # 고아 가드
            review.append(ReviewItem("orphan_unit", u["surface"], "Unit", None,
                          reason=f"공정태그 '{u.get('process_tag')}' 미해소", doc_id=doc_id))
            continue
        hit = resolve_or_capture(sk, u["surface"], "Unit", proc_id)
        if hit:
            sk.add_provenance(hit, doc_id, u["surface"])        # 매칭 = 동의어 누적됨
        else:
            review.append(ReviewItem("new_unit", u["surface"], "Unit", proc_id, doc_id=doc_id))


def mode_extract_factors(sk, doc, doc_id, review):
    subs  = [n.canonical_name for n in sk.nodes.values() if n.category == "Process"]
    units = [n.canonical_name for n in sk.nodes.values() if n.category == "Unit"]
    for f in llm_factors(doc, subs, units):
        target = resolve_anchor(sk, f["attach_to"])
        if target is None:                                      # 고아 가드
            review.append(ReviewItem("orphan_factor", f["surface"], "Property", None,
                          reason=f"부착대상 '{f['attach_to']}' 미해소", doc_id=doc_id))
            continue
        hit = resolve_or_capture(sk, f["surface"], "Property", target)
        if hit:
            sk.add_provenance(hit, doc_id, f["surface"])
        else:
            review.append(ReviewItem("new_factor", f["surface"], "Property", target,
                          spec=f.get("spec"), doc_id=doc_id))
