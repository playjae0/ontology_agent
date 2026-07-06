# -*- coding: utf-8 -*-
"""엔티티 해소(매칭) — 동의어 수집의 심장. skeleton은 인자로 받음."""
import json
import config
from llm_client import llm_json


def match_entity(surface, candidates, category) -> dict:
    if config.USE_MOCK:                                   # 오프라인: 문자열 규칙
        s = surface.replace(" ", "")
        for n in candidates:
            for nm in [n.canonical_name, *n.aliases]:
                t = nm.replace(" ", "")
                if s == t or s in t or t in s:
                    return {"type": "match", "matched_id": n.id, "confidence": 0.95}
        return {"type": "new", "matched_id": None, "confidence": 0.3}
    # 실물: LLM 개체해소
    cand = [{"id": n.id, "name": n.canonical_name, "aliases": n.aliases,
             "attached_to": n.attached_to} for n in candidates]
    sys = ("당신은 개체해소 판정기다. 표면 단어가 아니라 의미·문맥으로 같은 개념인지 판정하라. "
           "애매하면 병합하지 말고 uncertain. confidence 0~1.")
    usr = json.dumps({"mention": surface, "category": category, "candidates": cand,
        "instruction": '{"type":"match|new|uncertain","matched_id":"..|null","confidence":0.0}'},
        ensure_ascii=False)
    return llm_json(sys, usr)


def resolve_or_capture(sk, surface, category, anchor_id=None):
    """기존과 매칭되면 동의어 누적 후 id 반환, 신규면 None."""
    nid = sk.idx.get(surface)
    if nid and sk.nodes[nid].category == category:
        return nid
    cands = sk.find_candidates(surface, category, anchor_id)
    if cands:
        d = match_entity(surface, cands, category)
        if d["type"] == "match" and d.get("confidence", 0) >= config.MATCH_THRESHOLD:
            sk.add_alias(d["matched_id"], surface)        # ★ 동의어 저장
            return d["matched_id"]
    return None


def resolve_anchor(sk, name):
    """인자 부착대상(unit 우선, 없으면 세부공정) 해소."""
    for cat in ("Unit", "Process"):
        nid = resolve_or_capture(sk, name, cat)
        if nid:
            return nid
    return None
