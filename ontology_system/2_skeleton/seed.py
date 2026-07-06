# -*- coding: utf-8 -*-
"""공정 골격 시드 (Tier1) — ★ 사람이 직접 채우는 구조 ★

이 파일이 전체 품질의 출발점. LLM은 이 골격을 생성할 수 없고 '부착만' 한다.
계층은 무한 깊이 지원(part_of). 형제 간 순서(precedes)는 나열 순서를 따른다.

PROCESS_TREE 표기:
  - dict  : 자식이 더 있는 공정 {이름: 자식들}
  - list  : 잎(leaf) 공정들 (자식 없음)
대공정 → 세부공정 → 하위공정 ... 깊이는 원하는 만큼.
확장: 조립 검증 후 "전극"/"화성" 키 추가 (엔진은 그대로 재사용).
"""
from models import Node, Edge

PROCESS_TREE = {
    "조립": {
        # 세부공정: [하위공정 ...]   ← 하위공정은 사내 실제 명칭으로 교체 (예시임)
        "노칭":       ["전극 언와인딩", "노칭 타발", "스크랩 배출"],     # 예시 3개 — 실제 10~20개로
        "스태킹":     ["탭 정렬", "적층", "고정 테이핑"],               # 예시
        "탭용접":     ["TODO: 하위공정들"],
        "패키징":     ["TODO: 하위공정들"],
        "전해액주입": ["TODO: 하위공정들"],
        "실링":       ["TODO: 하위공정들"],
    },
    # "전극": { ... },   # 검증 후 확장
    # "화성": { ... },
}

_LEVEL = {0: "대공정", 1: "세부공정", 2: "하위공정"}


def _seed_level(sk, items, parent_id=None, depth=0):
    """한 계층을 시드: 형제 간 precedes(나열 순서), 부모와 part_of. 자식 있으면 재귀."""
    label = _LEVEL.get(depth, "공정")
    iterable = items.items() if isinstance(items, dict) else [(x, None) for x in items]
    prev = None
    for name, children in iterable:
        nid = sk.add_node(Node("", name, "Process", f"{name}({label})", status="confirmed"))
        if parent_id:
            sk.add_edge(Edge(nid, "part_of", parent_id, "seed", status="confirmed"))
        if prev:
            sk.add_edge(Edge(prev, "precedes", nid, "seed", status="confirmed"))
        prev = nid
        if children:
            _seed_level(sk, children, nid, depth + 1)


def seed_process_tree(sk, tree: dict = PROCESS_TREE):
    _seed_level(sk, tree)
