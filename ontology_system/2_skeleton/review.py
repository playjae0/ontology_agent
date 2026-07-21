# -*- coding: utf-8 -*-
"""승인 — 신규 항목을 뼈대에 부착. skeleton은 인자로."""
from models import Node, Edge


def approve(sk, it):
    if it.kind == "new_unit":
        uid = sk.add_node(Node("", it.surface, "Unit", f"{sk.name(it.attach_to)}의 설비",
                               attached_to=it.attach_to, status="confirmed"))
        sk.add_edge(Edge(uid, "part_of", it.attach_to, "approved", status="confirmed"))
        return f"Unit '{it.surface}' → part_of '{sk.name(it.attach_to)}'"
    if it.kind == "new_factor":
        pid = sk.add_node(Node("", it.surface, "Property", "", spec=it.spec,
                               attached_to=it.attach_to, status="confirmed"))
        sk.add_edge(Edge(it.attach_to, "has_property", pid, "approved", status="confirmed"))
        return (f"인자 '{it.surface}'(spec={it.spec}) ← "
                f"'{sk.name(it.attach_to)}'[{sk.nodes[it.attach_to].category}]")
    return f"[보류] {it.kind}: {it.surface} ({it.reason})"
