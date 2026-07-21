# -*- coding: utf-8 -*-
"""Mode D 언급 추출 — '이 청크가 주제로서 서술하는' 뼈대 개체만. (스친 단어 제외)"""
import json
import config
from llm_client import llm_json


def llm_chunk_mentions(chunk_text, section, names_by_cat):
    """names_by_cat: {"Process": [...], "Unit": [...], "Property": [...]} canonical 목록."""
    if config.USE_MOCK:                       # 규칙 기반 데모 (스모크용)
        res = []
        t = chunk_text.replace(" ", "")
        for surf, cat in [("노칭 프레스", "Unit"), ("노칭프레스", "Unit"),
                          ("스태커", "Unit"), ("초음파 융착기", "Unit"),
                          ("노칭 정밀도", "Property"), ("노칭정밀도", "Property"),
                          ("적층 정렬도", "Property")]:
            if surf.replace(" ", "") in t:
                if not any(m["surface"].replace(" ", "") == surf.replace(" ", "") for m in res):
                    res.append({"surface": surf, "category_hint": cat})
        return res

    sys_p = ("당신은 제조 문서 청크의 '주제'를 식별한다. 이 청크가 주제로서 서술하는 "
             "공정/설비/인자 개체만 추출하라. 지나가며 언급만 된 단어는 제외하라. "
             "애매하면 빼는 쪽을 택하라.")
    usr = json.dumps({
        "section_hint": section,
        "chunk_text": chunk_text,
        "known_entities": names_by_cat,
        "instruction": '{"mentions":[{"surface":"..","category_hint":"Process|Unit|Property"}]}',
    }, ensure_ascii=False)
    return llm_json(sys_p, usr).get("mentions", [])
