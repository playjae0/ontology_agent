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
