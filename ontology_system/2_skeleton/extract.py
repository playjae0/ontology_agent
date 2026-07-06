# -*- coding: utf-8 -*-
"""LLM 추출 (모드별). USE_MOCK이면 규칙기반 데모."""
import json
import config
from llm_client import llm_json


def llm_units(doc, sub_names):
    """Mode A: 설비(unit) + 소속 세부공정(process_tag) 추출."""
    if config.USE_MOCK:
        res = []
        if "노칭 프레스" in doc or "노칭프레스" in doc:
            res.append({"surface": "노칭 프레스" if "노칭 프레스" in doc else "노칭프레스",
                        "process_tag": "노칭공정" if "노칭공정" in doc else "노칭"})
        if "스태커" in doc:
            res.append({"surface": "스태커", "process_tag": "스태킹"})
        if "주액기" in doc:
            res.append({"surface": "주액기", "process_tag": "전해액주입"})
        return res
    sys = ("제조 문서에서 설비(unit)를 추출한다. 각 설비의 소속 세부공정을 process_tag로 표기하되 "
           "반드시 아래 목록 중 하나(없으면 null). 측정값·인자·문서메타는 제외.")
    usr = json.dumps({"sub_processes": sub_names, "document": doc,
        "instruction": '{"units":[{"surface":"..","process_tag":"..|null"}]}'}, ensure_ascii=False)
    return llm_json(sys, usr).get("units", [])


def llm_factors(doc, sub_names, unit_names):
    """Mode B: 관리인자(Property) + 부착대상(attach_to) 추출."""
    if config.USE_MOCK:
        res = []
        for surf, tgt in [("노칭 정밀도", "노칭 프레스"), ("적층 정렬도", "스태커"),
                          ("절단 정밀도", "노칭 프레스"), ("노칭정밀도", "노칭프레스")]:
            if surf in doc:
                res.append({"surface": surf, "attach_to": tgt, "spec": None})
        return res
    sys = ("제조 문서에서 관리인자(Property)를 추출한다. 각 인자가 붙는 attach_to는 세부공정명 또는 "
           "그 아래 설비명 중 하나. 규격값은 spec으로 분리, 실측값·날짜·사건은 제외.")
    usr = json.dumps({"sub_processes": sub_names, "units": unit_names, "document": doc,
        "instruction": '{"factors":[{"surface":"..","attach_to":"..","spec":"..|null"}]}'},
        ensure_ascii=False)
    return llm_json(sys, usr).get("factors", [])
