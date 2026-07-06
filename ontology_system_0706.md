# ontology_system — 전체 코드 모음 (knowledge document용)
4단계 파이프라인: 1_parsing → 2_skeleton → 3_content → 4_query.
단계 사이는 파일 계약(parsed JSON / assembly_skeleton.json / contents.json)으로 분리.
아래는 각 파일의 경로와 전체 내용. (실행은 USE_MOCK=1로 설치·API 없이 동작)

======================================================================
## 파일 트리
======================================================================
```
ontology_system/
├── README.md
├── common/        config.py  models.py  llm_client.py  embeddings.py
├── 1_parsing/     parser_adapter.py  parse_to_json.py
├── parsed/        DEMO1.chunks.json  DEMO2.chunks.json
├── 2_skeleton/    seed  skeleton  matching  extract  modes  review
│                  ingest_parsed  run  eval  golden_set.json  viz  visualize  to_neo4j
├── 3_content/     content_store.py  extract_content.py  mode_d.py
├── 4_query/       query.py
└── data/          (산출물: assembly_skeleton.json, contents.json — 실행 시 생성)
```

======================================================================
## README.md
======================================================================
```markdown
# 온톨로지 시스템 — 3단계 구조 (파싱 / 뼈대 / 콘텐츠)

단계 사이는 **파일 계약**으로만 만난다. 어느 단계를 고쳐도 다른 단계 코드는 안 건드린다.

```
1_parsing  ──(parsed/*.chunks.json)──▶  2_skeleton  ──(data/*.json)──▶  3_content  ──▶  4_query
 사내 파서                                Mode A/B (뼈)                     Mode D (살)      GraphRAG 검색
                                          └▶ assembly_skeleton.json        └▶ contents.json  (읽기 전용)
공통: common/ (config·llm_client·embeddings·models)     의존 방향: 3 → 2 → common (단방향)
```

## 디렉토리

| 위치 | 내용 | 비고 |
|---|---|---|
| `common/` | config, llm_client, embeddings, models | **전 단계 공유.** 게이트웨이/경로는 config 한 곳 |
| `1_parsing/` | parser_adapter(★사내 파서 연결점), parse_to_json | 산출: `parsed/<DOC>.chunks.json` |
| `parsed/` | 파싱 산출물 (계약 #1) | DEMO1·DEMO2 = mock 데모용 샘플 |
| `2_skeleton/` | skeleton·matching·extract·modes·review·seed(★사람 입력)·eval·viz·visualize·to_neo4j + **run / ingest_parsed** | 산출: `data/assembly_skeleton.json` |
| `3_content/` | content_store·extract_content·**mode_d** | 산출: `data/contents.json` |
| `4_query/` | **query.py** — 링킹→관계탐색→청크수집→LLM답변 | **읽기 전용** (질문은 alias로 누적 안 함) |
| `data/` | 뼈대 + 콘텐츠층 (계약 #2, #3) | 진실의 원천 |

## 실행 (mock — 설치·API 불필요)

```bash
cd 2_skeleton
python run.py                                # 시드 + parsed/ 샘플 인입(Mode A/B) → 뼈대 저장
python eval.py                               # 골든셋 평가 (mock 숫자는 스모크용)
python visualize.py 노칭                      # 서브트리 Mermaid
python to_neo4j.py                           # Neo4j 적재 Cypher

cd ../3_content
python mode_d.py ../parsed/DEMO1.chunks.json # 청크 → describes 연결 → contents.json

cd ../4_query
python query.py "노칭 프레스 금형 관리 어떻게 해?"   # GraphRAG 질의 (동의어 표현도 OK)
```

실물 순서: 사내 파서 연결(1) → `parse_to_json.py 문서 DOC_ID` → `ingest_parsed.py`(2, 승인) → `mode_d.py`(3).
같은 parsed JSON을 2단계가 먼저(뼈), 3단계가 나중(살) 소비한다. **A/B+승인 후 D** — D는 노드를 만들 수 없으므로 뼈가 먼저 서 있어야 한다.

## Mode D 쓰기 규칙 (층 분리)

- 뼈대 노드 **생성 금지** — resolve만. 매칭 성공 시 **동의어 누적만 허용**(콘텐츠가 사전을 살찌움)
- 미해소 mention → `orphan_chunk_link` 리뷰 (뼈대 반영은 사람 검토 → Mode A/B 경로로만)
- 링킹 0건 청크도 `linked=False`로 보존 / describes 대상은 Process·Unit·Property만(화이트리스트)
- 문서 개정 → `reingest_doc(doc_id)` 자동 (mode_d 재실행 시 해당 문서 청크·엣지 교체)

## 회사 PC 연결점 (★)

1. `common/config.py` — 게이트웨이/모델/`USE_MOCK=0`
2. `1_parsing/parser_adapter.py` — 사내 파서 → 청크 dict 리스트 (계약: text/section/meta)
3. `2_skeleton/seed.py` — PROCESS_TREE 사내 명칭 (대공정→세부공정→하위공정, 중첩 dict)
4. `2_skeleton/golden_set.json` — 평가 정답 20~30건

## 원칙 (불변)

- 뼈대 골격은 사람 고정(Tier1), 설비·인자는 발견→승인(Tier2), 서술은 연결만(Mode D)
- id 불변(N/C 분리), 임베딩 비저장(재생성 가능한 도구), LLM이 판정자, 동의어 누적
- 진실 = 그래프(노드·엣지) + 청크 원문. Neo4j/임베딩 인덱스는 그 위의 뷰/캐시
- 4_query는 읽기 전용 — 질문 속 표현을 alias로 누적하지 않음(비검증 입력, 사전 오염 방지)
- 다음: 링킹/검색 골든셋 측정 → 필요 시 청크 임베딩 보조검색·vector DB (측정이 정당화할 때)
```

======================================================================
## common/config.py
======================================================================
```python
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
```

======================================================================
## common/models.py
======================================================================
```python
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
```

======================================================================
## common/llm_client.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""게이트웨이 LLM 클라이언트 + JSON 헬퍼 — ★ 연결점: 사내 게이트웨이 ★"""
import json
import config

_client = None


def _get_client():
    global _client
    if _client is None:
        from openai import OpenAI
        _client = OpenAI(base_url=config.GATEWAY_URL, api_key=config.API_KEY)
    return _client


def llm_json(system: str, user: str) -> dict:
    resp = _get_client().chat.completions.create(
        model=config.CHAT_MODEL, temperature=0,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}])
    txt = resp.choices[0].message.content.strip()
    txt = txt.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        s, e = txt.find("{"), txt.rfind("}")
        return json.loads(txt[s:e + 1])
```

======================================================================
## common/embeddings.py
======================================================================
```python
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
```

======================================================================
## 1_parsing/parser_adapter.py
======================================================================
```python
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
```

======================================================================
## 1_parsing/parse_to_json.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""[1단계 엔트리포인트] 문서 → parsed/<DOC_ID>.chunks.json (파일 계약 #1)

사용:
  python parse_to_json.py <문서경로> <DOC_ID>
예:
  python parse_to_json.py /docs/공정백과_조립.docx ENCY01
"""
import sys, os, json
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("common", "1_parsing"):
    sys.path.insert(0, os.path.join(_ROOT, _p))

import config
from parser_adapter import parse_to_chunks


def main():
    if len(sys.argv) < 3:
        print(__doc__); return
    path, doc_id = sys.argv[1], sys.argv[2]
    chunks = parse_to_chunks(path)
    out = {"doc_id": doc_id, "source_path": path, "chunks": chunks}
    dst = os.path.join(config.PARSED_DIR, f"{doc_id}.chunks.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"[저장] {dst}  (청크 {len(chunks)}개)")


if __name__ == "__main__":
    main()
```

======================================================================
## parsed/DEMO1.chunks.json
======================================================================
```json
{
  "doc_id": "DEMO1",
  "source_path": "(샘플) 조립공정 기술자료.pptx",
  "chunks": [
    {
      "text": "노칭 공정은 노칭 프레스로 전극을 재단한다. 노칭 정밀도와 노칭 프레스의 절단 정밀도가 핵심 관리 인자이다.",
      "section": "슬라이드 3 — 노칭 공정 개요",
      "meta": {"page": 3}
    },
    {
      "text": "스태커로 음극과 양극을 적층한다. 적층 정렬도를 관리한다.",
      "section": "슬라이드 5 — 스태킹 공정 개요",
      "meta": {"page": 5}
    },
    {
      "text": "노칭 프레스는 서보 구동 방식으로 전극 탭 형상을 타발하는 설비다. 금형 클리어런스가 절단면 품질을 좌우하며, 타발 속도와 하사점 정밀도가 버(burr) 발생량에 직접 영향을 준다. 금형 마모 주기는 타발 횟수 기준으로 관리한다.",
      "section": "슬라이드 12 — 설비 상세: 노칭 프레스",
      "meta": {"page": 12}
    },
    {
      "text": "초음파 융착기는 혼(horn)과 앤빌 사이에 소재를 두고 고주파 진동 에너지로 접합하는 설비다. 가압력과 진폭, 융착 시간이 접합 강도를 결정한다.",
      "section": "슬라이드 15 — 설비 상세: 초음파 융착기",
      "meta": {"page": 15}
    }
  ]
}
```

======================================================================
## parsed/DEMO2.chunks.json
======================================================================
```json
{
  "doc_id": "DEMO2",
  "source_path": "(샘플) 노칭 이슈대응 보고.pptx",
  "chunks": [
    {
      "text": "노칭공정에서 노칭프레스 마모로 재단 품질이 저하된다. 노칭정밀도 재점검이 필요하다.",
      "section": "슬라이드 2 — 이슈 요약",
      "meta": {"page": 2}
    }
  ]
}
```

======================================================================
## 2_skeleton/seed.py
======================================================================
```python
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
```

======================================================================
## 2_skeleton/skeleton.py
======================================================================
```python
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
```

======================================================================
## 2_skeleton/matching.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""엔티티 해소(매칭) — 동의어 수집의 심장. skeleton은 인자로 받음."""
import json
import config
from llm_client import llm_json


def match_entity(surface, candidates, category) -> dict:
    if config.USE_MOCK:                                   # 오프라인: 문자열 규칙
        s = surface.replace(" ", "")
        for n in candidates:
            for nm in [n.canonical_name, *n.aliases]:
                t = nm.replace(" ", "")
                if s == t or s in t or t in s:
                    return {"type": "match", "matched_id": n.id, "confidence": 0.95}
        return {"type": "new", "matched_id": None, "confidence": 0.3}
    # 실물: LLM 개체해소
    cand = [{"id": n.id, "name": n.canonical_name, "aliases": n.aliases,
             "attached_to": n.attached_to} for n in candidates]
    sys = ("당신은 개체해소 판정기다. 표면 단어가 아니라 의미·문맥으로 같은 개념인지 판정하라. "
           "애매하면 병합하지 말고 uncertain. confidence 0~1.")
    usr = json.dumps({"mention": surface, "category": category, "candidates": cand,
        "instruction": '{"type":"match|new|uncertain","matched_id":"..|null","confidence":0.0}'},
        ensure_ascii=False)
    return llm_json(sys, usr)


def resolve_or_capture(sk, surface, category, anchor_id=None):
    """기존과 매칭되면 동의어 누적 후 id 반환, 신규면 None."""
    nid = sk.idx.get(surface)
    if nid and sk.nodes[nid].category == category:
        return nid
    cands = sk.find_candidates(surface, category, anchor_id)
    if cands:
        d = match_entity(surface, cands, category)
        if d["type"] == "match" and d.get("confidence", 0) >= config.MATCH_THRESHOLD:
            sk.add_alias(d["matched_id"], surface)        # ★ 동의어 저장
            return d["matched_id"]
    return None


def resolve_anchor(sk, name):
    """인자 부착대상(unit 우선, 없으면 세부공정) 해소."""
    for cat in ("Unit", "Process"):
        nid = resolve_or_capture(sk, name, cat)
        if nid:
            return nid
    return None
```

======================================================================
## 2_skeleton/extract.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""LLM 추출 (모드별). USE_MOCK이면 규칙기반 데모."""
import json
import config
from llm_client import llm_json


def llm_units(doc, sub_names):
    """Mode A: 설비(unit) + 소속 세부공정(process_tag) 추출."""
    if config.USE_MOCK:
        res = []
        if "노칭 프레스" in doc or "노칭프레스" in doc:
            res.append({"surface": "노칭 프레스" if "노칭 프레스" in doc else "노칭프레스",
                        "process_tag": "노칭공정" if "노칭공정" in doc else "노칭"})
        if "스태커" in doc:
            res.append({"surface": "스태커", "process_tag": "스태킹"})
        if "주액기" in doc:
            res.append({"surface": "주액기", "process_tag": "전해액주입"})
        return res
    sys = ("제조 문서에서 설비(unit)를 추출한다. 각 설비의 소속 세부공정을 process_tag로 표기하되 "
           "반드시 아래 목록 중 하나(없으면 null). 측정값·인자·문서메타는 제외.")
    usr = json.dumps({"sub_processes": sub_names, "document": doc,
        "instruction": '{"units":[{"surface":"..","process_tag":"..|null"}]}'}, ensure_ascii=False)
    return llm_json(sys, usr).get("units", [])


def llm_factors(doc, sub_names, unit_names):
    """Mode B: 관리인자(Property) + 부착대상(attach_to) 추출."""
    if config.USE_MOCK:
        res = []
        for surf, tgt in [("노칭 정밀도", "노칭 프레스"), ("적층 정렬도", "스태커"),
                          ("절단 정밀도", "노칭 프레스"), ("노칭정밀도", "노칭프레스")]:
            if surf in doc:
                res.append({"surface": surf, "attach_to": tgt, "spec": None})
        return res
    sys = ("제조 문서에서 관리인자(Property)를 추출한다. 각 인자가 붙는 attach_to는 세부공정명 또는 "
           "그 아래 설비명 중 하나. 규격값은 spec으로 분리, 실측값·날짜·사건은 제외.")
    usr = json.dumps({"sub_processes": sub_names, "units": unit_names, "document": doc,
        "instruction": '{"factors":[{"surface":"..","attach_to":"..","spec":"..|null"}]}'},
        ensure_ascii=False)
    return llm_json(sys, usr).get("factors", [])
```

======================================================================
## 2_skeleton/modes.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""모드 A(설비 구축) / B(인자 추출). 고아 가드 포함. skeleton/review는 인자로."""
from models import ReviewItem
from matching import resolve_or_capture, resolve_anchor
from extract import llm_units, llm_factors


def mode_build_units(sk, doc, doc_id, review):
    subs = [n.canonical_name for n in sk.nodes.values() if n.category == "Process"]
    for u in llm_units(doc, subs):
        proc_id = resolve_or_capture(sk, u["process_tag"], "Process") if u.get("process_tag") else None
        if proc_id is None:                                     # 고아 가드
            review.append(ReviewItem("orphan_unit", u["surface"], "Unit", None,
                          reason=f"공정태그 '{u.get('process_tag')}' 미해소", doc_id=doc_id))
            continue
        hit = resolve_or_capture(sk, u["surface"], "Unit", proc_id)
        if hit:
            sk.add_provenance(hit, doc_id, u["surface"])        # 매칭 = 동의어 누적됨
        else:
            review.append(ReviewItem("new_unit", u["surface"], "Unit", proc_id, doc_id=doc_id))


def mode_extract_factors(sk, doc, doc_id, review):
    subs  = [n.canonical_name for n in sk.nodes.values() if n.category == "Process"]
    units = [n.canonical_name for n in sk.nodes.values() if n.category == "Unit"]
    for f in llm_factors(doc, subs, units):
        target = resolve_anchor(sk, f["attach_to"])
        if target is None:                                      # 고아 가드
            review.append(ReviewItem("orphan_factor", f["surface"], "Property", None,
                          reason=f"부착대상 '{f['attach_to']}' 미해소", doc_id=doc_id))
            continue
        hit = resolve_or_capture(sk, f["surface"], "Property", target)
        if hit:
            sk.add_provenance(hit, doc_id, f["surface"])
        else:
            review.append(ReviewItem("new_factor", f["surface"], "Property", target,
                          spec=f.get("spec"), doc_id=doc_id))
```

======================================================================
## 2_skeleton/review.py
======================================================================
```python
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
```

======================================================================
## 2_skeleton/ingest_parsed.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""[2단계] parsed JSON → Mode A(설비) → 승인 → Mode B(인자)  (파일 계약 소비자)

기존 modes/review 함수를 '그대로' 사용한다. 파싱은 이 단계에 없다 — parsed/*.chunks.json만 먹는다.
단독 실행:  python ingest_parsed.py ../parsed/DEMO1.chunks.json
"""
import sys, os, json
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("common", "2_skeleton"):
    sys.path.insert(0, os.path.join(_ROOT, _p))

import config
from modes import mode_build_units, mode_extract_factors
from review import approve


def load_parsed(parsed_path: str):
    with open(parsed_path, encoding="utf-8") as f:
        d = json.load(f)
    doc = "\n".join(c["text"] for c in d["chunks"])   # Mode A/B는 통텍스트 소비
    return d["doc_id"], doc


def ingest_parsed(sk, parsed_path, auto=True, review=None):
    review = review if review is not None else []
    doc_id, doc = load_parsed(parsed_path)
    print(f"\n■ {doc_id} 인입 (parsed: {os.path.basename(parsed_path)})")

    qA = []
    mode_build_units(sk, doc, doc_id, qA)
    print(f"  [Mode A 설비] 신규/보류 {len(qA)}건"
          + ("" if qA else "  (전부 기존과 매칭→동의어 누적)"))
    if auto:
        for it in qA:
            print("    ✓", approve(sk, it))
    else:
        review.extend(qA)

    qB = []
    mode_extract_factors(sk, doc, doc_id, qB)
    print(f"  [Mode B 인자] 신규/보류 {len(qB)}건"
          + ("" if qB else "  (전부 기존과 매칭→동의어 누적)"))
    if auto:
        for it in qB:
            print("    ✓", approve(sk, it))
    else:
        review.extend(qB)

    return review


if __name__ == "__main__":
    from skeleton import Skeleton
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(0)
    sk = Skeleton.load(config.SKELETON_PATH)
    ingest_parsed(sk, sys.argv[1])
    sk.save(config.SKELETON_PATH)
    print(f"\n[저장] {config.SKELETON_PATH}")
```

======================================================================
## 2_skeleton/run.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""[2단계 엔트리포인트] 시드 → parsed JSON 인입(Mode A/B) → 리포트 → 저장
데모(USE_MOCK=1, 기본): parsed/DEMO1·DEMO2 샘플로 동작. 실물: 사내 parsed JSON 경로로.
"""
import sys, os, glob
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("common", "2_skeleton"):
    sys.path.insert(0, os.path.join(_ROOT, _p))

import config
from skeleton import Skeleton
from seed import seed_process_tree, PROCESS_TREE
from ingest_parsed import ingest_parsed
from viz import report, print_subgraph


def main():
    sk = Skeleton()
    seed_process_tree(sk)                       # Tier1: 사람이 정한 골격
    n_proc = sum(1 for n in sk.nodes.values() if n.category == "Process")
    print(f"[시드] 대공정={list(PROCESS_TREE.keys())}  Process 노드 {n_proc}개(전 계층)  "
          f"(unit/인자=0, USE_MOCK={config.USE_MOCK})")

    # parsed/ 의 샘플 인입 (실물: 원하는 parsed JSON들을 나열)
    for path in sorted(glob.glob(os.path.join(config.PARSED_DIR, "*.chunks.json"))):
        ingest_parsed(sk, path)

    report(sk)
    print_subgraph(sk, "노칭")

    sk.save(config.SKELETON_PATH)
    print(f"\n[저장] {config.SKELETON_PATH}")


if __name__ == "__main__":
    main()
```

======================================================================
## 2_skeleton/eval.py
======================================================================
```python
# -*- coding: utf-8 -*-
import sys as _s, os as _o
_R = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
for _p in ("common", "2_skeleton"):
    _s.path.insert(0, _o.path.join(_R, _p))
"""골든셋 평가 — '되는지'를 느낌이 아니라 숫자로 판정. 순수 추가(파이프라인 불간섭).

측정 지표
  1) Recall@k : find_candidates가 정답 노드를 상위 k 후보에 포함하는 비율 (임베딩/렉시컬 신뢰 관리)
  2) MRR      : 정답의 평균 역순위 (상위 노출 정도)
  3) 신규탐지 : '신규여야 함' 케이스를 실제로 신규로 판정하는 비율 (read-only, 부작용 없음)
  4) plateau  : 문서별 신규 엔티티율 수렴 → Phase1 완료 신호

★ 주의 ★ USE_MOCK=1이면 embed()가 해시라 Recall@k/MRR 숫자는 '무의미'(크래시 없이 도는지 스모크용).
         실제 판정은 USE_MOCK=0 + BGE-M3 + 실데이터 골든셋에서 한다.
"""
import json
import config
from skeleton import Skeleton
from matching import match_entity      # read-only 호출(별칭 누적 안 함)


def load_golden(path=config.GOLDEN_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def eval_recall_mrr(sk, golden, k=config.EVAL_K):
    cases = [g for g in golden["cases"]
             if g.get("expected_canonical") and "TODO" not in g["expected_canonical"]]
    hits, rr, details = 0, 0.0, []
    for g in cases:
        exp_id = sk.idx.get(g["expected_canonical"])
        if exp_id is None:
            details.append((g["surface"], "기대노드없음(골격확인)", 0)); continue
        cands = sk.find_candidates(g["surface"], g["category"], top_k=k)
        ids = [c.id for c in cands]
        rank = ids.index(exp_id) + 1 if exp_id in ids else 0
        if rank:
            hits += 1; rr += 1.0 / rank
        details.append((g["surface"], g["expected_canonical"], rank))
    n = len(details) or 1
    return {"recall@k": round(hits / n, 3), "mrr": round(rr / n, 3),
            "n": len(details), "k": k, "details": details}


def eval_new_detection(sk, golden, k=config.EVAL_K):
    """신규여야 하는 케이스가 실제로 신규로 판정되는지 (read-only)."""
    cases = [g for g in golden["cases"] if g.get("expected") == "NEW"]
    correct, details = 0, []
    for g in cases:
        nid = sk.idx.get(g["surface"])
        matched = nid if (nid and sk.nodes[nid].category == g["category"]) else None
        if matched is None:
            cands = sk.find_candidates(g["surface"], g["category"], top_k=k)
            if cands:
                d = match_entity(g["surface"], cands, g["category"])
                if d["type"] == "match" and d.get("confidence", 0) >= config.MATCH_THRESHOLD:
                    matched = d["matched_id"]
        ok = matched is None
        correct += ok
        details.append((g["surface"], "✓ 신규" if ok else f"✗ 오매칭→{sk.name(matched)}"))
    n = len(cases) or 1
    return {"new_accuracy": round(correct / n, 3), "n": len(cases), "details": details}


def detect_plateau(new_counts, window=3, thresh=1):
    return len(new_counts) >= window and all(c <= thresh for c in new_counts[-window:])


def main():
    if config.USE_MOCK:
        print("[경고] USE_MOCK=1 — 해시 임베딩이라 Recall@k/MRR 숫자는 무의미(스모크 테스트용).")
        print("       실제 판정은 USE_MOCK=0 + BGE-M3 + 실데이터 골든셋에서.\n")

    sk = Skeleton.load(config.GOLDEN_SKELETON)
    golden = load_golden()

    rm = eval_recall_mrr(sk, golden)
    print(f"[Recall@{rm['k']}] {rm['recall@k']}   [MRR] {rm['mrr']}   (매칭 케이스 {rm['n']}건)")
    for s, e, r in rm["details"]:
        print(f"   {s:16s} → 기대 '{e}'   rank={r if r else 'MISS'}")

    nd = eval_new_detection(sk, golden)
    print(f"\n[신규탐지 정확도] {nd['new_accuracy']}   (신규 케이스 {nd['n']}건)")
    for s, v in nd["details"]:
        print(f"   {s:16s} → {v}")

    ex = golden.get("doc_new_counts_example", [])
    if ex:
        flag = "수렴(Phase1 완료신호)" if detect_plateau(ex) else "미수렴"
        print(f"\n[plateau] new_counts={ex} → {flag}")


if __name__ == "__main__":
    main()
```

======================================================================
## 2_skeleton/golden_set.json
======================================================================
```json
{
  "_comment_1": "골든셋: 표면형 → 기대결과. 'F느낌'이 아닌 '숫자'로 판정하기 위한 정답지.",
  "_comment_2": "★중요★ surface는 aliases에 아직 없는 '새 변형'이어야 recall(검색력)을 측정한다. 이미 별칭인 단어를 넣으면 정확매칭으로 100%가 나와 의미 없음.",
  "_comment_3": "expected_canonical = 기대하는 기존 노드의 대표이름 (id는 시드 순서로 바뀌므로 canonical로 지정). 신규여야 하는 경우는 expected:'NEW'.",
  "_comment_4": "목표 20~30건. 아래는 샘플 4건 + TODO. 사내 실제 변형명/약어/동의어로 채울 것. 임베딩이 약한 케이스(짧은 약어, 글자는 다른데 의미 같은 동의어)를 일부러 넣어야 진짜 검증됨.",

  "cases": [
    { "surface": "노칭 press기", "category": "Unit",     "expected_canonical": "노칭 프레스", "note": "영문혼용 변형" },
    { "surface": "적층정렬",     "category": "Property", "expected_canonical": "적층 정렬도", "note": "축약 변형" },
    { "surface": "면저항",       "category": "Property", "expected": "NEW",                  "note": "기존에 없음 → 신규여야" },
    { "surface": "TODO_사내변형명", "category": "Unit",   "expected_canonical": "TODO_기존노드명", "note": "TODO: 20~30건 채우기" }
  ],

  "_comment_5": "plateau(신규 엔티티율 수렴) 예시 — 실제로는 문서 인입 시 doc별 신규 수를 누적해 측정.",
  "doc_new_counts_example": [5, 3, 1, 0, 0]
}
```

======================================================================
## 2_skeleton/viz.py
======================================================================
```python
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
```

======================================================================
## 2_skeleton/visualize.py
======================================================================
```python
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
```

======================================================================
## 2_skeleton/to_neo4j.py
======================================================================
```python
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
```

======================================================================
## 3_content/content_store.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""콘텐츠 저장소 — 청크(C 카운터) + describes 엣지. 뼈대와 물리적 분리(contents.json).
의존 방향: 콘텐츠 → 뼈대 (단방향. 뼈대는 콘텐츠를 모름. 코어 무수정).

쓰기 규칙(층 분리의 집행):
  - 뼈대 노드 생성 없음 (이 모듈엔 그런 기능 자체가 없음)
  - describes 대상은 Process/Unit/Property만 (화이트리스트)
  - 링킹 0건 청크도 저장 (linked=False, 데이터 보존 + 리뷰 신호)
  - 문서 개정 → reingest_doc(doc_id): 그 문서의 청크·엣지 통째 삭제 후 재인입
"""
import json
import config

ALLOWED_DESCRIBES_TARGETS = {"Process", "Unit", "Property"}


class ContentStore:
    def __init__(self):
        self.chunks = {}          # cid -> {doc_id, text, section, meta, linked}
        self.describes = []       # {source: cid, target: node_id}
        self._c = 0

    def mint(self):
        self._c += 1
        return f"C{self._c:04d}"

    def add_chunk(self, doc_id, text, section="", meta=None) -> str:
        cid = self.mint()
        self.chunks[cid] = {"doc_id": doc_id, "text": text, "section": section,
                            "meta": meta or {}, "linked": False}
        return cid

    def add_describes(self, cid, node) -> bool:
        """node: 뼈대 Node 객체. 화이트리스트 검사 + 중복 방지. 성공 시 linked=True."""
        if node.category not in ALLOWED_DESCRIBES_TARGETS:
            return False
        for e in self.describes:
            if e["source"] == cid and e["target"] == node.id:
                return True
        self.describes.append({"source": cid, "target": node.id})
        self.chunks[cid]["linked"] = True
        return True

    def chunks_for_node(self, node_id) -> list:
        """describes 역추적 — 검색(D-2)의 3단계가 쓸 기본 연산."""
        return [e["source"] for e in self.describes if e["target"] == node_id]

    def reingest_doc(self, doc_id):
        drop = [cid for cid, c in self.chunks.items() if c["doc_id"] == doc_id]
        for cid in drop:
            del self.chunks[cid]
        self.describes = [e for e in self.describes if e["source"] not in drop]
        return len(drop)

    def stats(self):
        linked = sum(1 for c in self.chunks.values() if c["linked"])
        return {"chunks": len(self.chunks), "linked": linked,
                "unlinked": len(self.chunks) - linked, "describes": len(self.describes)}

    def save(self, path=config.CONTENTS_PATH):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"chunks": self.chunks, "describes": self.describes,
                       "_c": self._c}, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path=config.CONTENTS_PATH):
        st = cls()
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            st.chunks = d["chunks"]; st.describes = d["describes"]; st._c = d["_c"]
        except FileNotFoundError:
            pass                                   # 첫 실행: 빈 저장소
        return st
```

======================================================================
## 3_content/extract_content.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""Mode D 언급 추출 — '이 청크가 주제로서 서술하는' 뼈대 개체만. (스친 단어 제외)"""
import json
import config
from llm_client import llm_json


def llm_chunk_mentions(chunk_text, section, names_by_cat):
    """names_by_cat: {"Process": [...], "Unit": [...], "Property": [...]} canonical 목록."""
    if config.USE_MOCK:                       # 규칙 기반 데모 (스모크용)
        res = []
        t = chunk_text.replace(" ", "")
        for surf, cat in [("노칭 프레스", "Unit"), ("노칭프레스", "Unit"),
                          ("스태커", "Unit"), ("초음파 융착기", "Unit"),
                          ("노칭 정밀도", "Property"), ("노칭정밀도", "Property"),
                          ("적층 정렬도", "Property")]:
            if surf.replace(" ", "") in t:
                if not any(m["surface"].replace(" ", "") == surf.replace(" ", "") for m in res):
                    res.append({"surface": surf, "category_hint": cat})
        return res

    sys_p = ("당신은 제조 문서 청크의 '주제'를 식별한다. 이 청크가 주제로서 서술하는 "
             "공정/설비/인자 개체만 추출하라. 지나가며 언급만 된 단어는 제외하라. "
             "애매하면 빼는 쪽을 택하라.")
    usr = json.dumps({
        "section_hint": section,
        "chunk_text": chunk_text,
        "known_entities": names_by_cat,
        "instruction": '{"mentions":[{"surface":"..","category_hint":"Process|Unit|Property"}]}',
    }, ensure_ascii=False)
    return llm_json(sys_p, usr).get("mentions", [])
```

======================================================================
## 3_content/mode_d.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""[3단계 엔트리포인트] Mode D — 청크를 뼈대에 describes로 연결 (콘텐츠층 인입)

쓰기 규칙: 뼈대 노드 생성 금지(resolve만). 동의어 누적만 허용(안전 쓰기).
미해소 mention → orphan_chunk_link 리뷰 (뼈대 반영은 사람 검토 → Mode A/B 경로로만).

사용:  python mode_d.py ../parsed/DEMO1.chunks.json
선행:  2단계(run.py 또는 ingest_parsed.py)로 뼈대가 먼저 만들어져 있어야 함.
"""
import sys, os, json
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("common", "2_skeleton", "3_content"):
    sys.path.insert(0, os.path.join(_ROOT, _p))

import config
from models import ReviewItem
from skeleton import Skeleton
from matching import resolve_or_capture          # 기존 매칭 그대로 재사용 (무수정)
from content_store import ContentStore
from extract_content import llm_chunk_mentions

_TRY_ORDER = {"Unit": ["Unit", "Process", "Property"],
              "Process": ["Process", "Unit", "Property"],
              "Property": ["Property", "Unit", "Process"]}


def _resolve_mention(sk, mention):
    """category_hint 우선으로 해소 시도. 성공 시 (node_id), 실패 시 None.
    resolve_or_capture는 매칭 성공 시 동의어를 누적한다(허용된 안전 쓰기)."""
    for cat in _TRY_ORDER.get(mention.get("category_hint"), ["Unit", "Process", "Property"]):
        nid = resolve_or_capture(sk, mention["surface"], cat)
        if nid:
            return nid
    return None


def ingest_content(sk, store, parsed_path, review):
    with open(parsed_path, encoding="utf-8") as f:
        d = json.load(f)
    doc_id = d["doc_id"]

    dropped = store.reingest_doc(doc_id)             # 재인입: 기존분 제거
    if dropped:
        print(f"  (재인입: 기존 청크 {dropped}건 제거)")

    names_by_cat = {}
    for n in sk.nodes.values():
        names_by_cat.setdefault(n.category, []).append(n.canonical_name)

    print(f"\n■ {doc_id} 콘텐츠 인입 (청크 {len(d['chunks'])}개)")
    for c in d["chunks"]:
        cid = store.add_chunk(doc_id, c["text"], c.get("section", ""), c.get("meta"))
        mentions = llm_chunk_mentions(c["text"], c.get("section", ""), names_by_cat)
        for m in mentions:
            nid = _resolve_mention(sk, m)
            if nid:
                store.add_describes(cid, sk.nodes[nid])
                print(f"  ✓ {cid} -describes-> {sk.nodes[nid].canonical_name}"
                      f" [{sk.nodes[nid].category}]  (표면형: {m['surface']})")
            else:
                review.append(ReviewItem("orphan_chunk_link", m["surface"],
                              m.get("category_hint", "?"), None,
                              reason="뼈대에 해소 안 됨 — 구멍 신호", doc_id=doc_id))
                print(f"  ⚠ {cid} 미해소: '{m['surface']}' → orphan_chunk_link 리뷰")
        if not store.chunks[cid]["linked"]:
            print(f"  · {cid} 링킹 0건 (linked=False로 보존)")
    return review


def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    sk = Skeleton.load(config.SKELETON_PATH)        # 뼈대: 읽기 (+동의어 누적만)
    store = ContentStore.load()
    review = []
    ingest_content(sk, store, sys.argv[1], review)

    store.save()
    sk.save(config.SKELETON_PATH)                    # 누적된 동의어 반영
    s = store.stats()
    print(f"\n[콘텐츠층] 청크 {s['chunks']} (linked {s['linked']} / unlinked {s['unlinked']})"
          f"  describes {s['describes']}")
    print(f"[리뷰 대기] orphan_chunk_link {len(review)}건")
    for it in review:
        print(f"   - '{it.surface}' ({it.category}) @{it.doc_id}: {it.reason}")
    print(f"[저장] {config.CONTENTS_PATH}")


if __name__ == "__main__":
    main()
```

======================================================================
## 4_query/query.py
======================================================================
```python
# -*- coding: utf-8 -*-
"""[4단계 엔트리포인트] 질의(GraphRAG 검색) — 링킹 → 그래프 탐색 → 청크 수집 → LLM 답변

원칙:
  - 읽기 전용. 질문 속 표현을 alias로 누적하지 않는다 (사용자 입력은 비검증 — 사전 오염 방지).
  - 검색의 주력 = 동의어 사전(정확) + 관계 탐색. 임베딩은 사전 미스 시 폴백.
  - LLM은 그래프를 직접 읽지 않는다 — 이 모듈이 골라준 청크 원문만 본다.

사용:  python query.py "노칭 프레스 금형 관리 어떻게 해?"
선행:  2단계(뼈대) + 3단계(contents.json)가 만들어져 있어야 함.
"""
import sys, os, json
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("common", "2_skeleton", "3_content"):
    sys.path.insert(0, os.path.join(_ROOT, _p))

import config
from skeleton import Skeleton
from matching import match_entity                 # 판정만 재사용 (alias 누적 없음)
from content_store import ContentStore
from llm_client import llm_json

MAX_CHUNKS = 6        # LLM에 넣을 청크 상한 (과부하 방지)


# ── ① 엔티티 링킹 (읽기 전용) ──────────────────────────────────
def link_entities(sk, question):
    """질문 → 뼈대 노드 id 목록. 1) 사전 표면형 스캔(정확) 2) (실물) LLM 언급추출→매칭 폴백."""
    qn = question.replace(" ", "")
    hits = {}
    for surface, nid in sk.idx.items():           # 사전 스캔: alias가 일하는 곳
        if len(surface) >= 2 and surface.replace(" ", "") in qn:
            hits[nid] = max(hits.get(nid, 0), len(surface))   # 긴 표면형 우선
    if hits or config.USE_MOCK:
        return sorted(hits, key=lambda k: -hits[k])

    # 사전 미스 → LLM 언급 추출 후 후보매칭 (폴백, 읽기 전용: add_alias 안 함)
    sys_p = "질문에서 공정/설비/관리인자 개체 표현만 추출하라."
    usr = json.dumps({"question": question,
                      "instruction": '{"mentions":["..",".."]}'}, ensure_ascii=False)
    linked = []
    for m in llm_json(sys_p, usr).get("mentions", []):
        for cat in ("Unit", "Process", "Property"):
            cands = sk.find_candidates(m, cat)
            if cands:
                d = match_entity(m, cands, cat)
                if d["type"] == "match" and d.get("confidence", 0) >= config.MATCH_THRESHOLD:
                    linked.append(d["matched_id"]); break
    return linked


# ── ② 그래프 탐색 (관계로 범위 확장) ───────────────────────────
def expand_graph(sk, node_ids):
    """링킹된 노드의 이웃 수집: 자식(part_of), 인자(has_property), Property면 소유자."""
    ids = set(node_ids)
    for e in sk.edges:
        if e.relation == "part_of" and e.target in node_ids:
            ids.add(e.source)                      # 하위공정/설비
        if e.relation == "has_property" and e.source in node_ids:
            ids.add(e.target)                      # 그 개체의 인자
        if e.relation == "has_property" and e.target in node_ids:
            ids.add(e.source)                      # 인자의 소유 개체
    return ids


# ── ③ 청크 수집 (describes 역추적) ─────────────────────────────
def collect_chunks(store, direct_ids, expanded_ids):
    """직접 링킹 노드의 청크 우선, 확장 노드 청크 후순위. 중복 제거 + 상한."""
    ordered, seen = [], set()
    for tier in (direct_ids, expanded_ids - set(direct_ids)):
        for nid in tier:
            for cid in store.chunks_for_node(nid):
                if cid not in seen:
                    seen.add(cid); ordered.append(cid)
    return ordered[:MAX_CHUNKS]


# ── ④ LLM 답변 생성 ───────────────────────────────────────────
def answer(question, store, cids):
    blocks = []
    for cid in cids:
        c = store.chunks[cid]
        blocks.append(f"[{cid} | {c['doc_id']} | {c['section']}]\n{c['text']}")
    context = "\n\n".join(blocks)

    if config.USE_MOCK:
        return ("[MOCK 답변] (실물에선 LLM이 아래 청크로 답변 생성)\n\n--- 수집된 근거 ---\n"
                + context)

    sys_p = ("당신은 제조 공정 지식 어시스턴트다. 제공된 청크 원문에 근거해서만 답하라. "
             "근거에 없는 내용은 모른다고 말하라. 답변 끝에 사용한 출처([청크ID | 문서 | 섹션])를 표기하라.")
    usr = json.dumps({"question": question, "chunks": context,
                      "instruction": '{"answer":"...","sources":["C0001",".."]}'},
                     ensure_ascii=False)
    r = llm_json(sys_p, usr)
    return f"{r.get('answer','')}\n\n출처: {', '.join(r.get('sources', []))}"


# ── 파이프라인 ─────────────────────────────────────────────────
def query(question):
    sk = Skeleton.load(config.SKELETON_PATH)
    store = ContentStore.load()

    direct = link_entities(sk, question)
    if not direct:
        return "질문에서 뼈대 개체를 찾지 못했습니다. (사전 미등록 표현 — 동의어 보강 후보)"
    print(f"① 링킹: {[sk.nodes[i].canonical_name for i in direct]}")

    expanded = expand_graph(sk, direct)
    print(f"② 탐색: 관련 노드 {len(expanded)}개 "
          f"{[sk.nodes[i].canonical_name for i in expanded if i not in direct][:8]}")

    cids = collect_chunks(store, direct, expanded)
    print(f"③ 수집: 청크 {len(cids)}건 {cids}")
    if not cids:
        return "연결된 노드는 찾았으나 서술 청크가 없습니다. (콘텐츠층 미적재 영역)"

    print("④ 답변 생성:\n")
    return answer(question, store, cids)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
    else:
        print(query(" ".join(sys.argv[1:])))
```

