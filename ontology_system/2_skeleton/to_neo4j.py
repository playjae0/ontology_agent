# -*- coding: utf-8 -*-
import sys as _s, os as _o
_R = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
for _p in ("common", "2_skeleton"):
    _s.path.insert(0, _o.path.join(_R, _p))
"""Neo4j 적재 Cypher 생성 (Phase 2 미리보기) — 저장된 그래프 → graph.cypher.
실행: python to_neo4j.py
적재: Neo4j Browser에 붙여넣거나   cat graph.cypher | cypher-shell -u neo4j -p <pw>
"""
import config
from skeleton import Skeleton


def esc(s):
    return (s or "").replace("\\", "\\\\").replace("'", "\\'")


def to_cypher(sk):
    out = ["// ===== 노드 ====="]
    for n in sk.nodes.values():
        props = f"id:'{n.id}', name:'{esc(n.canonical_name)}', status:'{n.status}'"
        if n.aliases:
            props += ", aliases:[" + ", ".join(f"'{esc(a)}'" for a in n.aliases) + "]"
        if n.spec:
            props += f", spec:'{esc(n.spec)}'"
        out.append(f"MERGE (:{n.category} {{{props}}});")
    out.append("// ===== 관계 =====")
    rmap = {"part_of": "PART_OF", "precedes": "PRECEDES", "has_property": "HAS_PROPERTY"}
    for e in sk.edges:
        r = rmap.get(e.relation, e.relation.upper())
        out.append(f"MATCH (a {{id:'{e.source}'}}),(b {{id:'{e.target}'}}) MERGE (a)-[:{r}]->(b);")
    return "\n".join(out)


def main():
    sk = Skeleton.load(config.GOLDEN_SKELETON)
    cy = to_cypher(sk)
    open("graph.cypher", "w", encoding="utf-8").write(cy)
    print(cy)
    print(f"\n[저장] graph.cypher  (노드 {len(sk.nodes)}, 엣지 {len(sk.edges)})")


if __name__ == "__main__":
    main()
