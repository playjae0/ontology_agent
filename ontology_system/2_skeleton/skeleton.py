# -*- coding: utf-8 -*-
"""뼈대 상태 (코어) — 노드/엣지, id 발급, 동의어 인덱스, 후보 탐색, 용어사전, 저장"""
import json
from dataclasses import asdict
from models import Node, Edge
from embeddings import embed, cosine
import config


class Skeleton:
    def __init__(self):
        self.nodes = {}
        self.edges = []
        self._c = 0
        self.idx = {}                 # 표면형 → id (용어사전 런타임 조회표)

    def mint(self):
        self._c += 1
        return f"N{self._c:04d}"

    def add_node(self, n: Node) -> str:
        if not n.id:
            n.id = self.mint()
        if n.embedding is None:
            n.embedding = embed(f"{n.canonical_name}: {n.definition}")
        self.nodes[n.id] = n
        for a in [n.canonical_name, *n.aliases]:
            self.idx[a] = n.id
        return n.id

    def add_alias(self, nid: str, surface: str):
        n = self.nodes[nid]
        if surface and surface != n.canonical_name and surface not in n.aliases:
            n.aliases.append(surface)
            self.idx[surface] = nid

    def add_provenance(self, nid, doc_id, surface):
        self.nodes[nid].provenance.append({"doc_id": doc_id, "surface": surface})

    def add_edge(self, e: Edge):
        for x in self.edges:
            if (x.source, x.relation, x.target) == (e.source, e.relation, e.target):
                return
        self.edges.append(e)

    def name(self, nid):
        return self.nodes[nid].canonical_name

    def find_candidates(self, text, category, anchor_id=None, top_k=config.TOP_K):
        # 1) 정확 표면형 우선
        if text in self.idx and self.nodes[self.idx[text]].category == category:
            return [self.nodes[self.idx[text]]]
        pool = [n for n in self.nodes.values() if n.category == category]
        if not pool:
            return []
        q = embed(text)
        scored = []
        for n in pool:
            sim = cosine(q, n.embedding) if n.embedding else 0.0
            if anchor_id and n.attached_to == anchor_id:   # 문맥 가산 (id 기준)
                sim += 0.05
            scored.append((sim, n))
        scored.sort(key=lambda x: -x[0])
        return [n for _, n in scored[:top_k]]

    def export_dictionary(self):                            # 용어사전 산출
        out = {}
        for n in self.nodes.values():
            out.setdefault(n.category, {})[n.canonical_name] = list(n.aliases)
        return out

    def save(self, path):
        data = {"nodes": {k: {**asdict(v), "embedding": None} for k, v in self.nodes.items()},
                "edges": [asdict(e) for e in self.edges]}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path) -> "Skeleton":
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        sk = cls()
        for k, nd in d["nodes"].items():
            nd.pop("embedding", None)
            node = Node(**nd)
            node.embedding = embed(f"{node.canonical_name}: {node.definition}")
            sk.nodes[k] = node
            sk._c = max(sk._c, int(k[1:]))
            for a in [node.canonical_name, *node.aliases]:
                sk.idx[a] = k
        sk.edges = [Edge(**e) for e in d["edges"]]
        return sk
