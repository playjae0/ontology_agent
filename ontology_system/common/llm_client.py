# -*- coding: utf-8 -*-
"""게이트웨이 LLM 클라이언트 + JSON 헬퍼 — ★ 연결점: 사내 게이트웨이 ★"""
import json
import config

_client = None


def _get_client():
    global _client
    if _client is None:
        from openai import OpenAI
        _client = OpenAI(base_url=config.GATEWAY_URL, api_key=config.API_KEY)
    return _client


def llm_json(system: str, user: str) -> dict:
    resp = _get_client().chat.completions.create(
        model=config.CHAT_MODEL, temperature=0,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}])
    txt = resp.choices[0].message.content.strip()
    txt = txt.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        s, e = txt.find("{"), txt.rfind("}")
        return json.loads(txt[s:e + 1])
