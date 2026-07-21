# -*- coding: utf-8 -*-
import sys as _s, os as _o
_R = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
for _p in ("common", "2_skeleton"):
    _s.path.insert(0, _o.path.join(_R, _p))
"""시각화 (on-demand) — 저장된 그래프를 읽어 Mermaid 생성. 인입과 분리, 필요할 때만 실행.
사용:
  python visualize.py           # 전체 (노드 많으면 경고 — 가독성 위해 범위 권장)
  python visualize.py 노칭        # '노칭' 서브트리만 (스케일 회피 핵심)
출력: stdout + graph.mermaid (mermaid.live / VS Code / Notion에 붙여 렌더)
"""
import sys
import config
from skeleton import Skeleton


def collect_subtree(sk, root_id):
    nodes = {root_id}
    # 하위(part_of 자식) 재귀: part_of는 source=child, target=parent
    changed = True
    while changed:
        changed = False
        for e in sk.edges:
            if e.relation == "part_of" and e.target in nodes and e.source not in nodes:
                nodes.add(e.source); changed = True
    # 상위(부모 체인) 포함 — 맥락용
    changed = True
    while changed:
        changed = False
        for e in sk.edges:
            if e.relation == "part_of" and e.source in nodes and e.target not in nodes:
                nodes.add(e.target); changed = True
    # 인자(has_property) 포함
    for e in sk.edges:
        if e.relation == "has_property" and e.source in nodes:
            nodes.add(e.target)
    return nodes


def to_mermaid_subset(sk, ids):
    lines = ["flowchart LR"]
    for nid in ids:
        n = sk.nodes[nid]
        shape = {"Process": f'["{n.canonical_name}"]',
                 "Unit": f'[/"{n.canonical_name}"/]',
                 "Property": f'(["{n.canonical_name}"])'}[n.category]
        lines.append(f'  {nid}{shape}')
    for e in sk.edges:
        if e.source in ids and e.target in ids:
            if e.relation == "precedes":
                lines.append(f'  {e.source} --> {e.target}')
            elif e.relation == "part_of":
                lines.append(f'  {e.source} -.part_of.-> {e.target}')
            elif e.relation == "has_property":
                lines.append(f'  {e.source} -.has_property.-> {e.target}')
    # 카테고리 색상
    cat = lambda c: [nid for nid in ids if sk.nodes[nid].category == c]
    lines += ["  classDef proc fill:#2e5e8c,color:#fff;",
              "  classDef unit fill:#e8a33d,color:#222;",
              "  classDef prop fill:#7bbf6a,color:#222;"]
    if cat("Process"): lines.append("  class " + ",".join(cat("Process")) + " proc;")
    if cat("Unit"):    lines.append("  class " + ",".join(cat("Unit")) + " unit;")
    if cat("Property"):lines.append("  class " + ",".join(cat("Property")) + " prop;")
    return "\n".join(lines)


def main():
    sk = Skeleton.load(config.GOLDEN_SKELETON)
    scope = sys.argv[1] if len(sys.argv) > 1 else None
    if scope:
        rid = sk.idx.get(scope)
        if not rid:
            print(f"'{scope}' 노드 없음"); return
        ids = collect_subtree(sk, rid)
        print(f"[범위] '{scope}' 서브트리: 노드 {len(ids)}개\n")
    else:
        ids = set(sk.nodes.keys())
        if len(ids) > 40:
            print(f"[경고] 노드 {len(ids)}개 — 전체는 가독성 저하. 'python visualize.py <공정명>' 권장\n")
    mer = to_mermaid_subset(sk, ids)
    open("graph.mermaid", "w", encoding="utf-8").write(mer)
    print(mer)
    print("\n[저장] graph.mermaid")


if __name__ == "__main__":
    main()
