# safe-llm MVP

## 프로젝트 목적
이 프로젝트는 동일한 입력에 대해 아래 두 조건의 응답 품질을 비교하는 MVP입니다.
- Baseline: 입력 JSON만 사용
- Context-injected: 입력 JSON + `data/kb/*.json` 정적 컨텍스트 사용

핵심 실험 원칙:
- 동일 입력, 동일 모델, 동일 generation config
- 오직 KB 주입 여부만 다르게 유지

## 범위
이 MVP는 strict RAG가 아니라 lightweight RAG(static context injection)입니다.
- 포함: 프롬프트 주입 방식 비교
- 제외: 임베딩, 벡터 DB, retrieval, 웹 UI

## 디렉토리 구조
```text
.
├── data
│   ├── input
│   │   ├── input_example.json
│   │   └── input_schema.json
│   ├── kb
│   │   ├── laws.json
│   │   ├── guidelines.json
│   │   └── accident_cases.json
│   ├── output
│   │   └── output_schema.json
│   └── prompts
│       ├── system_prompt.txt
│       ├── baseline_prompt.txt
│       └── context_prompt.txt
├── outputs
├── src
│   ├── config.py
│   ├── load_json.py
│   ├── build_prompt.py
│   ├── gemini_client.py
│   ├── save_output.py
│   ├── validate_output.py
│   ├── render_html_report.py
│   ├── run_baseline.py
│   └── run_context_injected.py
├── requirements.txt
└── .env.example
```

## 입력/출력/KB 파일 역할
- 입력: `data/input/input_example.json`
- 출력 스키마: `data/output/output_schema.json`
- KB:
- `data/kb/laws.json`
- `data/kb/guidelines.json`
- `data/kb/accident_cases.json`

### 출력 스키마 핵심 포인트
`output_schema.json`은 단순 결과 나열이 아니라, 근거 추적을 위해 아래 항목에 `evidence_basis`를 요구합니다.
- `priority_risks[]`
- `risk_assessment_draft[]`
- `immediate_actions[]`
- `short_term_actions[]`
- `mid_term_actions[]`

`evidence_basis[]` 공통 필드:
- `source_type` (`LAW | GUIDELINE | ACCIDENT_CASE | INPUT_OBSERVATION`)
- `source_name`
- `source_id`
- `evidence_snippet`
- `why_relevant`

## 환경 설정
1. 의존성 설치
```bash
python3 -m pip install -r requirements.txt
```

2. 환경변수 설정 (`.env` 파일)
```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
GEMINI_MODEL=gemini-2.5-pro
GEMINI_TEMPERATURE=0.2
GEMINI_MAX_OUTPUT_TOKENS=4096
```

## 실행 방법
### Baseline
```bash
python3 src/run_baseline.py
```

### Context-injected
```bash
python3 src/run_context_injected.py
```

### 옵션 (공통)
- `--run-id <UTC_ID>`: 실행 식별자 직접 지정 (기본은 UTC 자동 생성)
- `--input-path <path>`
- `--output-schema-path <path>`

예시:
```bash
python3 src/run_baseline.py
python3 src/run_context_injected.py --run-id 20260327T060000Z
```

## 결과 저장 위치
- baseline: `outputs/baseline_{RUN_ID}/`
- context-injected: `outputs/context_injected_{RUN_ID}/`

각 실행 디렉토리 안에 다음 파일이 생성됩니다.
- `input_prompt.txt`
- `result_raw.txt`
- `result.json` (파싱 성공 시)
- `report.html` (파싱 성공 시)

실행 실패 시 동작:
- 해당 실행에서 새로 생성한 run 디렉토리는 자동 삭제됩니다.
- 단, 기존에 이미 존재하던 동일 `run_id` 디렉토리는 삭제하지 않습니다.

## 비교 포인트 (질적 평가 중심)
심사/평가에서는 양적 카운트보다 아래 질적 항목을 우선 확인하세요.

1. 근거 추적성(Traceability)
- 각 `priority_risks`, `risk_assessment_draft`, `actions` 항목에 `evidence_basis`가 실제로 채워져 있는가
- 근거가 단순 나열이 아니라 `evidence_snippet + why_relevant`로 논리 연결되는가

2. 입력-출력 정합성
- `INPUT_OBSERVATION` 근거가 실제 입력 JSON의 관찰값과 정확히 대응되는가
- 입력에 없는 사실을 단정하지 않았는가

3. 조치의 실행 가능성
- 조치가 추상적 문구가 아닌, 바로 실행 가능한 수준으로 구체적인가
- `owner`, `timeline`(단기/중기), `related_risk` 연결이 자연스러운가

4. 위험-조치 인과 일관성
- 높은 우선순위 위험에 대해 즉시/단기/중기 조치가 일관된 체계로 이어지는가
- `risk_assessment_draft`의 `control_gaps`와 `recommended_controls`가 맞물리는가

5. 근거 다양성
- 근거가 특정 유형에 치우치지 않고 `LAW/GUIDELINE/ACCIDENT_CASE/INPUT_OBSERVATION`을 균형 있게 활용하는가
- context-injected가 baseline 대비 더 풍부한 근거 스펙트럼을 보여주는가

6. 불확실성 처리
- 모르는 정보를 숨기지 않고 `missing_information`에 명확히 기재했는가
- final note에서 법적 최종판단 아님을 적절히 고지했는가

## 리포트 확인 방법
실행 후 생성되는 `report.html`에서 아래 순서로 보면 빠릅니다.
1. `2) 우선 위험요인`에서 위험 우선순위와 근거 품질 확인
2. `3) 위험성평가 초안`에서 작업-위험-통제갭-개선조치-근거 연결 확인
3. `4)~6) 조치`에서 즉시/단기/중기 실행 계획의 구체성 확인
4. `부록 A)`에서 실제 입력 프롬프트를 확인해 응답 차이 원인 검토