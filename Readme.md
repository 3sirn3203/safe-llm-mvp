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

## 비교 포인트
- `legal_and_guideline_basis` 존재 여부
- `priority_risks` 개수
- `immediate_actions` 개수
- `self_inspection_checklist` 개수
- raw 응답 길이 차이

## 예외/오류 동작
- API 키 누락: 명확한 에러 출력 후 종료
- KB 파일 누락(context 실행): 실패 처리
- JSON 파싱 실패: raw 저장 유지, 경고 출력
- output schema required top-level 키 누락: 경고 출력

## 트러블슈팅
- `Missing dependency 'google-genai'`:
- `python3 -m pip install -r requirements.txt` 실행
- `Missing GEMINI_API_KEY`:
- `.env`에 `GEMINI_API_KEY` 설정 확인
