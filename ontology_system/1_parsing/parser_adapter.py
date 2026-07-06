# -*- coding: utf-8 -*-
"""파서 어댑터 — ★ 연결점: 기존 사내 파서 (PPT/PDF/DOCX/Excel) ★

책임 범위: '경계와 섹션 힌트까지만'. 구조화·링킹 판단은 다운스트림(LLM) 몫.
출력 계약: list[dict]  — [{"text": str, "section": str, "meta": dict}, ...]
  - 청크 단위: 섹션/슬라이드 (Word=헤딩 섹션, PPT=슬라이드 1장, 표=통째 1청크)
  - 가이드 길이 200~1500자, 초과 시 문단 경계로 분할
"""


def parse_to_chunks(path: str) -> list:
    """기존 사내 파서 출력을 청크 dict 리스트로 변환해 반환.

    예시 골격 (사내 파서 출력 형태에 맞춰 채우기):
      raw = 사내파서.parse(path)
      chunks = []
      for sec in raw.sections:                 # Word: 헤딩 단위 / PPT: 슬라이드 단위
          chunks.append({"text": sec.to_text(),
                         "section": sec.title,          # 없으면 ""
                         "meta": {"page": sec.page}})
      return chunks
    """
    raise NotImplementedError("사내 파서를 연결하세요 (출력 계약: text/section/meta dict 리스트)")
