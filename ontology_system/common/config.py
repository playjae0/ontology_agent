# -*- coding: utf-8 -*-
"""설정 / 연결점 (공통) — ★ 회사 PC에서 여기를 채운다 ★
모든 단계(1_parsing / 2_skeleton / 3_content)가 이 파일 하나를 공유한다.
"""
import os

USE_MOCK        = os.environ.get("USE_MOCK", "1") == "1"   # 1=오프라인 데모 / 0=실물
GATEWAY_URL     = os.environ.get("LLM_GATEWAY_URL", "https://<사내게이트웨이>/v1")
API_KEY         = os.environ.get("LLM_API_KEY", "<KEY>")
CHAT_MODEL      = "claude-opus-4-7"
EMBED_MODEL     = "BAAI/bge-m3"
MATCH_THRESHOLD = 0.85
TOP_K           = 8

# ── 파일 계약 경로 (프로젝트 루트 기준 자동 계산) ─────────────────
ROOT            = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARSED_DIR      = os.path.join(ROOT, "parsed")                    # 계약 #1: 파싱 산출물
DATA_DIR        = os.path.join(ROOT, "data")
SKELETON_PATH   = os.path.join(DATA_DIR, "assembly_skeleton.json")  # 계약 #2: 뼈대
CONTENTS_PATH   = os.path.join(DATA_DIR, "contents.json")           # 계약 #3: 콘텐츠층
os.makedirs(DATA_DIR, exist_ok=True)

# ── 평가(eval) ─────────────────────────────────────────────────
EVAL_K          = TOP_K
GOLDEN_PATH     = os.path.join(ROOT, "2_skeleton", "golden_set.json")
GOLDEN_SKELETON = SKELETON_PATH
