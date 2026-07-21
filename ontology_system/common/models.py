# -*- coding: utf-8 -*-
"""데이터 모델 (공통)
원칙: id 불변·무의미. canonical_name/aliases만 가변. 엣지는 id 참조.
category: Process(공정 계층) | Unit(설비) | Property(인자)   * Chunk는 콘텐츠층(3_content) 소관
relation: part_of(계층) | precedes(순서) | has_property(인자연결)   * describes는 콘텐츠층 소관
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Node:
    id: str
    canonical_name: str
    category: str
    definition: str = ""
    aliases: list = field(default_factory=list)
    attached_to: Optional[str] = None
    spec: Optional[str] = None
    status: str = "proposed"
    provenance: list = field(default_factory=list)
    embedding: Optional[list] = None      # 런타임 매칭용. 저장 안 함(지식 아님)


@dataclass
class Edge:
    source: str
    relation: str
    target: str
    evidence: str = ""
    status: str = "proposed"
    provenance: list = field(default_factory=list)


@dataclass
class ReviewItem:
    kind: str          # new_unit | new_factor | orphan_unit | orphan_factor | orphan_chunk_link
    surface: str
    category: str
    attach_to: Optional[str]
    spec: Optional[str] = None
    reason: str = ""
    doc_id: str = ""


@dataclass
class ChunkRecord:
    """파싱 산출물(계약 #1)의 청크 1건 — 1_parsing이 만들고 2/3단계가 소비."""
    doc_id: str
    text: str                              # 청크 원문 (필수)
    section: str = ""                      # 헤딩/슬라이드 번호 힌트
    meta: dict = field(default_factory=dict)
