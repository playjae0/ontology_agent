# 온톨로지 에이전트 — LLM 활용 분석

> 이 문서는 `ontology_system/` 코드에서 LLM이 **어디에, 어느 수준으로, 어떤 프롬프트로** 쓰였는지를
> 외부 대화에서 설명 가능한 형태로 정리한 것입니다.

## 한 줄 요약

> **LLM은 "글을 써주는 생성기"가 아니라, 좁게 정의된 판정·추출만 맡는 "판정자(judge)"로 제한적·구조화되게 사용됩니다.**
> 지식은 그래프(노드·엣지)가 갖고, LLM은 그 그래프를 채우거나 조회하는 보조 도구입니다.

---

## 1. 공통 LLM 클라이언트 (`common/llm_client.py`)

모든 생성형 LLM 호출은 단일 함수 `llm_json(system, user)`를 통합니다.

```python
def llm_json(system: str, user: str) -> dict:
    resp = _get_client().chat.completions.create(
        model=config.CHAT_MODEL, temperature=0,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}])
    txt = resp.choices[0].message.content.strip()
    txt = txt.replace("```json", "").replace("```", "").strip()
    # ... JSON 파싱 (실패 시 { } 구간만 재파싱)
```

설정(`common/config.py`):

| 항목 | 값 | 의미 |
|---|---|---|
| `CHAT_MODEL` | `claude-opus-4-7` | 생성형 판정/답변 모델 |
| `EMBED_MODEL` | `BAAI/bge-m3` | 매칭 후보 랭킹용 임베딩 |
| `temperature` | `0` | 결정론적 출력 (재현성) |
| 출력 형식 | **JSON 강제** | 코드블록 벗겨내고 `{...}`만 파싱 |
| `USE_MOCK` | `1`(기본) / `0`(실물) | 1이면 전 호출이 규칙기반 폴백 → API 없이 데모 가능 |
| `MATCH_THRESHOLD` | `0.85` | 개체해소 매칭 확정 임계값 |
| `TOP_K` | `8` | 후보 상위 K |

게이트웨이는 OpenAI 호환 사내 엔드포인트를 경유합니다(`GATEWAY_URL`).

---

## 2. LLM이 실제로 호출되는 지점 — 총 5곳 + 임베딩 1곳

| # | 위치 | 단계 | LLM이 하는 일 | 출력 스키마 |
|---|---|---|---|---|
| 1 | `extract.py: llm_units` | 2 (Mode A) | 문서에서 **설비(Unit)** + 소속 세부공정 추출 | `{"units":[{"surface","process_tag"}]}` |
| 2 | `extract.py: llm_factors` | 2 (Mode B) | 문서에서 **관리인자(Property)** + 부착대상 추출 | `{"factors":[{"surface","attach_to","spec"}]}` |
| 3 | `matching.py: match_entity` | 2·3·4 공용 | **개체해소 판정** — 표면 단어가 아닌 의미로 같은 개념인지 | `{"type":"match\|new\|uncertain","matched_id","confidence"}` |
| 4 | `extract_content.py: llm_chunk_mentions` | 3 (Mode D) | 청크가 **"주제로서 서술하는"** 개체만 추출 (스친 단어 제외) | `{"mentions":[{"surface","category_hint"}]}` |
| 5 | `query.py: link_entities`(폴백) + `answer` | 4 | 질문 속 개체 추출(사전 미스 시만) + **최종 답변 생성** | `{"mentions":[..]}` / `{"answer","sources":[..]}` |
| — | `embeddings.py: embed` | 공통 | **BGE-M3 임베딩** — 매칭 후보 랭킹용 (지식 저장 X, 도구) | 벡터 |

---

## 3. 내부 프롬프트 (실물 모드에서 LLM에 실제로 들어가는 문구)

### ① 설비 추출 — Mode A (`extract.py:20`)
> "제조 문서에서 설비(unit)를 추출한다. 각 설비의 소속 세부공정을 process_tag로 표기하되 반드시 아래 목록 중 하나(없으면 null). 측정값·인자·문서메타는 제외."

user 프롬프트: `{"sub_processes": [...], "document": "...", "instruction": '{"units":[{"surface":"..","process_tag":"..|null"}]}'}`

### ② 관리인자 추출 — Mode B (`extract.py:36`)
> "제조 문서에서 관리인자(Property)를 추출한다. 각 인자가 붙는 attach_to는 세부공정명 또는 그 아래 설비명 중 하나. 규격값은 spec으로 분리, 실측값·날짜·사건은 제외."

user 프롬프트: `{"sub_processes": [...], "units": [...], "document": "...", "instruction": '{"factors":[{"surface":"..","attach_to":"..","spec":"..|null"}]}'}`

### ③ 개체해소 판정 — 동의어 통합의 심장 (`matching.py:20`)
> "당신은 개체해소 판정기다. 표면 단어가 아니라 의미·문맥으로 같은 개념인지 판정하라. 애매하면 병합하지 말고 uncertain. confidence 0~1."

user 프롬프트: `{"mention": "...", "category": "...", "candidates": [{id,name,aliases,attached_to}], "instruction": '{"type":"match|new|uncertain","matched_id":"..|null","confidence":0.0}'}`

### ④ 청크 주제 개체 추출 — Mode D (`extract_content.py:22`)
> "당신은 제조 문서 청크의 '주제'를 식별한다. 이 청크가 주제로서 서술하는 공정/설비/인자 개체만 추출하라. 지나가며 언급만 된 단어는 제외하라. **애매하면 빼는 쪽을 택하라.**"

user 프롬프트: `{"section_hint": "...", "chunk_text": "...", "known_entities": {...}, "instruction": '{"mentions":[{"surface":"..","category_hint":"Process|Unit|Property"}]}'}`

### ⑤ 최종 답변 생성 — GraphRAG (`query.py:90`)
> "당신은 제조 공정 지식 어시스턴트다. **제공된 청크 원문에 근거해서만 답하라. 근거에 없는 내용은 모른다고 말하라.** 답변 끝에 사용한 출처([청크ID | 문서 | 섹션])를 표기하라."

user 프롬프트: `{"question": "...", "chunks": "<수집된 청크 원문>", "instruction": '{"answer":"...","sources":["C0001",".."]}'}`

질문 링킹 폴백(`query.py:38`, 사전 미스 시에만):
> "질문에서 공정/설비/관리인자 개체 표현만 추출하라."

---

## 4. 활용 "수준"의 특징 — 왜 신중하게 쓴 설계인가

1. **LLM은 그래프를 직접 못 만진다.**
   LLM은 후보를 뽑거나(추출) 같은지 판정만(match) 하고, **실제 노드 생성은 사람 승인**(`review.py → approve`)을 거칩니다.
   Mode D는 아예 뼈대 노드 생성 금지 — 해소(resolve)만 허용하고 동의어 누적만 합니다.

2. **판정은 LLM, 검색은 사전·그래프.**
   질의(4단계)에서 링킹은 먼저 **동의어 사전(정확 매칭, `sk.idx`)**으로 하고,
   LLM 개체추출은 사전이 실패했을 때만 폴백으로 씁니다.

3. **RAG 경계가 명확하다.**
   답변 생성 시 LLM은 그래프를 직접 읽지 않고, **코드가 골라준 청크 원문만** 봅니다(최대 6개, `MAX_CHUNKS`).
   "근거에 없으면 모른다" + 출처 표기 강제 → 환각 억제.

4. **결정론 지향.**
   temperature=0 + JSON 스키마 강제 + "애매하면 빼라/병합 말라"는 보수적 지시 → 재현성과 안전성 우선.

5. **임베딩은 지식이 아니라 도구.**
   BGE-M3 벡터는 저장하지 않고(재생성 가능, `skeleton.save`가 `embedding=None`) 매칭 후보 랭킹에만 씁니다.
   "진실은 그래프, 임베딩은 캐시/뷰"라는 원칙(README).

---

## 5. 결론

LLM 활용도는 **"중간 수준의, 잘 통제된 사용"** 입니다.
파이프라인 곳곳(추출·개체해소·답변)에 LLM이 들어가 있지만, 각 호출이

- (a) 좁은 단일 작업,
- (b) 구조화 JSON 출력,
- (c) 사람 승인 또는 사전/그래프 게이트로 감싸여 있어

LLM의 자유도를 의도적으로 낮춰 놓은 아키텍처입니다.
LLM은 "판정과 추출"을, 그래프는 "지식과 진실"을, 사람은 "골격 확정과 승인"을 담당하는 **역할 분리**가 핵심입니다.

---

## 부록: LLM 호출 흐름 (한눈에)

```
[1_parsing]  사내 파서 → parsed/*.chunks.json          (LLM 미사용)
     │
[2_skeleton]
   run.py ─▶ Mode A: llm_units ────┐
            Mode B: llm_factors ───┤─▶ match_entity(개체해소) ─▶ (미해소) 리뷰 ─▶ 사람 승인(approve)
                                    └─ embed(후보 랭킹)
     │  산출: data/assembly_skeleton.json
[3_content]
   mode_d.py ─▶ llm_chunk_mentions(주제 개체) ─▶ resolve_or_capture(match_entity 재사용)
                                                  └─ describes 엣지 연결 / 미해소는 orphan 리뷰
     │  산출: data/contents.json
[4_query]  (읽기 전용)
   query.py ─▶ ① 링킹(사전 우선, LLM 폴백) ─▶ ② 그래프 탐색 ─▶ ③ 청크 수집 ─▶ ④ answer(LLM 답변)
```
