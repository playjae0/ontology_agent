# -*- coding: utf-8 -*-
"""임베딩 + 유사도 — ★ 연결점: BGE-M3 로컬 ★
역할: '지식 저장'이 아니라 매칭 후보를 찾는 '도구'. (그래프가 지식, 임베딩은 헬퍼)
저장도 안 함(skeleton.save가 embedding=None). USE_MOCK이면 해시 폴백으로 오프라인 동작.
"""
import hashlib
import config

_embedder = None


def _get_embedder():
    global _embedder
    if _embedder is None:
        from sentence_transformers import SentenceTransformer
        _embedder = SentenceTransformer(config.EMBED_MODEL)
    return _embedder


def embed(text: str) -> list:
    if not config.USE_MOCK:
        try:
            return _get_embedder().encode(text, normalize_embeddings=True).tolist()
        except Exception as e:
            print(f"[embed] BGE-M3 로드 실패({e}) → 해시 폴백")
    h = hashlib.sha256(text.encode()).digest()
    v = [b / 255.0 for b in h[:16]]
    n = sum(x * x for x in v) ** 0.5 or 1.0
    return [x / n for x in v]


def cosine(a, b) -> float:
    s = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    return s / (na * nb + 1e-9)
