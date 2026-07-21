# -*- coding: utf-8 -*-
"""리포트 / 시각화 — 분포, 용어사전, 그래프 출력, Mermaid."""
from collections import Counter


def report(sk):
    print("\n" + "=" * 60)
    print("[최종 분포]")
    print("  category :", dict(Counter(n.category for n in sk.nodes.values())))
    print("  relation :", dict(Counter(e.relation for e in sk.edges)))

    print("\n[용어사전 — 누적된 동의어]")
    for cat, d in sk.export_dictionary().items():
        for canon, al in d.items():
            if al:
                print(f"  ({cat}) {canon}  ⇐  {al}")


def print_subgraph(sk, sub_name):
    print(f"\n[{sub_name} 세부공정 그래프]")
    for e in sk.edges:
        if e.relation == "part_of" and sk.name(e.target) == sub_name:
            print(f"  {sub_name} ─part_of─ {sk.name(e.source)} (설비)")
    for e in sk.edges:
        if e.relation == "has_property":
            t = sk.nodes[e.source]
            print(f"  {t.canonical_name}[{t.category}] ─has_property─ {sk.name(e.target)}")


def to_mermaid(sk) -> str:
    lines = ["flowchart LR"]
    # 노드 선언 — 카테고리별 모양: Process[사각] / Unit[/평행사변형/] / Property([둥근])
    for n in sk.nodes.values():
        if n.category == "Process":
            lines.append(f'  {n.id}["{n.canonical_name}"]')
        elif n.category == "Unit":
            lines.append(f'  {n.id}[/"{n.canonical_name}"/]')
        elif n.category == "Property":
            lines.append(f'  {n.id}(["{n.canonical_name}"])')
    # 관계 — precedes(순서, 실선) / part_of(계층, 점선) / has_property(인자, 점선)
    for e in sk.edges:
        if e.relation == "precedes":
            lines.append(f'  {e.source} --> {e.target}')
        elif e.relation == "part_of":
            lines.append(f'  {e.source} -.part_of.-> {e.target}')
        elif e.relation == "has_property":
            lines.append(f'  {e.source} -.has_property.-> {e.target}')
    return "\n".join(lines)
