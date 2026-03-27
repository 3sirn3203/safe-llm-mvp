MVP Implementation Todo

0. 목표

이 MVP의 목적은 4인 규모 금속가공 소공장을 가정했을 때, 동일한 사용자 입력에 대해 아래 두 조건의 응답 품질 차이를 비교하는 것이다.
	1.	Baseline
	•	Gemini API에 기본 시스템/유저 프롬프트만 넣어서 호출
	2.	Context-injected
	•	Gemini API에 동일한 입력 + data/kb/의 정적 도메인 컨텍스트(JSON 기반)를 함께 넣어서 호출

이 MVP는 엄밀한 retrieval system이 아니라, lightweight RAG / static context injection 방식으로 구현한다.
	•	embedding 없음
	•	vector DB 없음
	•	retrieval 없음
	•	data/kb/*.json 전체 또는 병합된 내용을 prompt에 주입하는 방식 사용

⸻

1. 현재 디렉토리 구조

.
├── data
│   ├── input
│   │   ├── input_example.json
│   │   └── input_schema.json
│   ├── kb
│   │   ├── accident_cases.json
│   │   ├── guidelines.json
│   │   └── laws.json
│   ├── output
│   │   └── output_schema.json
│   └── prompts
├── outputs
├── Readme.md
├── requirements.txt
├── src
└── todo


⸻

2. 구현 원칙
	•	입력은 data/input/input_example.json을 사용한다.
	•	출력은 반드시 data/output/output_schema.json의 구조를 따르도록 유도한다.
	•	Baseline과 Context-injected는 같은 입력, 같은 모델, 같은 generation config를 사용한다.
	•	차이는 오직 도메인 컨텍스트(JSON KB)의 주입 여부만 있어야 한다.
	•	결과는 모두 outputs/ 아래에 저장한다.
	•	프롬프트는 사람이 수정 가능하도록 data/prompts/에 분리 저장한다.
	•	코드 구조는 단순하고 재현 가능하게 유지한다.

⸻

3. 최종 구현 범위

이번 MVP에서 구현해야 하는 것은 아래와 같다.

필수 구현
	•	Gemini API 호출 클라이언트 작성
	•	JSON 입력 파일 로더 작성
	•	KB JSON 로더 작성
	•	prompt builder 작성
	•	baseline 실행 스크립트 작성
	•	context-injected 실행 스크립트 작성
	•	결과 JSON 저장 기능 작성
	•	실행 방법을 Readme.md에 정리

선택 구현
	•	baseline / context-injected 결과를 나란히 저장하는 comparison markdown 생성
	•	output schema 간단 검증 로직 추가
	•	generation config를 별도 파일로 분리

⸻

4. 데이터 파일 역할 정의

4.1 입력 데이터
	•	data/input/input_schema.json
	•	사업주 입력 형식 정의
	•	data/input/input_example.json
	•	4인 금속가공 소공장 예시 입력

4.2 출력 데이터
	•	data/output/output_schema.json
	•	모델이 따라야 하는 출력 구조 정의

4.3 KB 데이터
	•	data/kb/laws.json
	•	관련 법령/고시/제도 요약
	•	data/kb/guidelines.json
	•	KOSHA 및 실무 가이드 요약
	•	data/kb/accident_cases.json
	•	금속가공/절단/용접/적치 관련 사고사례 요약

4.4 프롬프트 데이터

data/prompts/ 아래에 아래 파일들을 생성할 것:
	•	system_prompt.txt
	•	baseline_prompt.txt
	•	context_prompt.txt

⸻

5. src 디렉토리 내 생성할 파일

src/ 아래에 최소 아래 파일들을 생성한다.
	•	config.py
	•	load_json.py
	•	build_prompt.py
	•	gemini_client.py
	•	run_baseline.py
	•	run_context_injected.py
	•	save_output.py

파일별 책임은 아래와 같다.

config.py
	•	환경변수 로드
	•	모델명, temperature, max tokens 등 generation config 정의
	•	기본 경로 상수 정의

load_json.py
	•	JSON 파일 공통 로드 함수
	•	입력 파일, KB 파일, output schema 파일 로드 함수

build_prompt.py
	•	system prompt 로드
	•	baseline prompt 조합
	•	context-injected prompt 조합
	•	output schema를 prompt 안에 삽입하는 함수
	•	KB를 문자열 컨텍스트로 직렬화하는 함수

gemini_client.py
	•	Gemini API 클라이언트 초기화
	•	prompt를 입력받아 응답 텍스트를 반환하는 함수 작성
	•	예외 처리 포함

run_baseline.py
	•	입력 JSON 로드
	•	output schema 로드
	•	baseline prompt 생성
	•	Gemini 호출
	•	결과를 outputs/baseline_result.json 등에 저장

run_context_injected.py
	•	입력 JSON 로드
	•	KB JSON 로드
	•	output schema 로드
	•	context-injected prompt 생성
	•	Gemini 호출
	•	결과를 outputs/context_result.json 등에 저장

save_output.py
	•	응답 raw text 저장
	•	가능하면 parsed json 저장
	•	timestamp 또는 실행 구분값 저장 지원

⸻

6. 프롬프트 설계 요구사항

6.1 system prompt에 반드시 들어갈 내용
	•	모델의 역할:
	•	“대한민국 5인 미만 소규모 제조·가공 사업장의 최소 안전관리 체계 초안을 작성하는 AI 보조 시스템”
	•	금지 사항:
	•	법적 최종판단을 단정적으로 하지 말 것
	•	입력에 없는 사실을 단정하지 말 것
	•	한국 맥락과 무관한 일반론만 나열하지 말 것
	•	출력 규칙:
	•	반드시 output schema 구조를 따를 것
	•	한국어로 답변할 것
	•	가능한 한 구체적이고 실행 가능하게 작성할 것

6.2 baseline prompt 요구사항
	•	입력 JSON만 사용
	•	외부 도메인 컨텍스트 없이 응답 생성
	•	output schema를 반드시 따르라고 명시

6.3 context prompt 요구사항
	•	입력 JSON + data/kb/*.json 내용을 함께 사용
	•	KB를 근거로 응답하라고 명시
	•	법령/가이드라인/사고사례를 legal_and_guideline_basis에 반영하라고 명시
	•	output schema를 반드시 따르라고 명시

⸻

7. KB 직렬화 방식

이번 MVP에서는 retrieval 없이 KB 전체를 prompt에 넣는다.

구현 요구사항
	•	laws.json, guidelines.json, accident_cases.json을 모두 로드
	•	하나의 문자열 블록으로 직렬화
	•	각 문서의 title, source_name, summary, keywords 중심으로 넣기
	•	너무 긴 원문 전체를 넣지 말고 JSON 그대로 넣거나 요약형 문자열로 넣기

예시 포맷:

[LAW]
- title: ...
- source_name: ...
- summary: ...
- keywords: ...

[GUIDELINE]
- title: ...
- source_name: ...
- summary: ...
- keywords: ...

[ACCIDENT_CASE]
- title: ...
- source_name: ...
- summary: ...
- cause: ...
- prevention: ...


⸻

8. 출력 저장 규칙

outputs/ 아래에 아래 파일들을 저장하도록 구현한다.
	•	outputs/baseline_result_raw.txt
	•	outputs/baseline_result.json
	•	outputs/context_result_raw.txt
	•	outputs/context_result.json

선택적으로 아래도 생성 가능:
	•	outputs/comparison.md

저장 원칙
	•	raw text와 parsed json을 분리 저장
	•	JSON 파싱 실패 시 raw text는 반드시 남길 것
	•	에러 발생 시 에러 메시지를 파일로 남기거나 콘솔에 명확히 출력할 것

⸻

9. 구현 순서

아래 순서대로 구현할 것.

Step 1. 환경 세팅
	•	requirements.txt 정리
	•	Gemini SDK 추가
	•	.env에서 API 키를 읽도록 구성
	•	.env.example 작성

예상 환경변수:
	•	GEMINI_API_KEY
	•	GEMINI_MODEL (옵션)

Step 2. 데이터 로더 작성
	•	load_json.py 구현
	•	입력 JSON 로드 확인
	•	KB JSON 로드 확인
	•	output schema 로드 확인

Step 3. 프롬프트 파일 생성
	•	data/prompts/system_prompt.txt 작성
	•	data/prompts/baseline_prompt.txt 작성
	•	data/prompts/context_prompt.txt 작성

Step 4. 프롬프트 빌더 구현
	•	input JSON을 문자열로 넣는 함수 작성
	•	output schema를 문자열로 넣는 함수 작성
	•	KB JSON을 문자열 컨텍스트로 변환하는 함수 작성
	•	baseline prompt builder 작성
	•	context-injected prompt builder 작성

Step 5. Gemini 클라이언트 구현
	•	API 호출 함수 구현
	•	generation config 적용
	•	에러 처리 구현

Step 6. 실행 스크립트 구현
	•	run_baseline.py 구현
	•	run_context_injected.py 구현

Step 7. 결과 저장 구현
	•	raw text 저장
	•	parsed json 저장
	•	JSON 파싱 실패 처리

Step 8. 문서화
	•	Readme.md에 실행 방법 정리
	•	입력/출력/KB 파일 역할 설명
	•	baseline vs context-injected 차이 설명

⸻

10. output schema 준수 유도 방식

모델 응답이 자유서술로 흐르지 않게 아래 원칙을 적용한다.
	•	“반드시 JSON 객체 하나만 출력하라”고 명시
	•	markdown fence 없이 출력하라고 명시
	•	키 이름은 output_schema.json을 그대로 따르라고 명시
	•	알 수 없는 값은 비워두지 말고 missing_information에 넣으라고 명시

추가 권장:
	•	가능하면 Gemini의 structured output 지원 여부 확인
	•	지원이 애매하면 prompt 기반 강제 + 후처리 파싱으로 처리

⸻

11. 비교 실험 조건 고정

재현 가능한 비교를 위해 아래 값을 고정한다.
	•	동일 모델 사용
	•	동일 temperature 사용
	•	동일 max output tokens 사용
	•	동일 input 사용
	•	동일 output schema 사용
	•	차이는 KB 주입 여부만 유지

권장 기본값:
	•	model: gemini-2.5-pro 또는 사용 가능한 안정 모델
	•	temperature: 0.2
	•	response style: JSON only

⸻

12. comparison 문서 생성 규칙 (선택)

가능하면 outputs/comparison.md를 자동 생성한다.

포함 내용:
	•	baseline 결과 파일 경로
	•	context result 파일 경로
	•	두 결과의 길이 차이
	•	legal_and_guideline_basis 존재 여부
	•	priority_risks 개수
	•	immediate_actions 개수
	•	self_inspection_checklist 개수
	•	사람이 읽고 비교할 수 있도록 raw output 링크/경로 명시

⸻

13. 예외 처리 요구사항
	•	API key 누락 시 명확한 에러 출력
	•	KB 파일 누락 시 context-injected 실행 실패 처리
	•	JSON 파싱 실패 시 raw text 저장
	•	output schema를 따르지 않는 경우 경고 출력
	•	네트워크/API 에러 예외 처리

⸻

14. Readme에 반드시 포함할 내용
	•	프로젝트 목적
	•	디렉토리 구조 설명
	•	입력 파일 설명
	•	KB 파일 설명
	•	실행 방법
	•	baseline 실행 명령
	•	context-injected 실행 명령
	•	결과 저장 위치
	•	이번 MVP가 strict RAG가 아니라 lightweight RAG라는 점

⸻

15. 이번 MVP에서 하지 않는 것

아래 항목은 이번 범위에서 제외한다.
	•	벡터 DB 구축
	•	embedding 생성
	•	top-k retrieval
	•	멀티모달 이미지 직접 분석
	•	웹 서버 / 프론트엔드 구현
	•	사용자 인터랙티브 UI 구현
	•	정교한 자동 평가 모델 구현

⸻

16. 완료 기준 (Definition of Done)

아래 조건을 만족하면 MVP 구현 완료로 본다.
	•	python src/run_baseline.py 실행 시 결과가 outputs/에 저장된다.
	•	python src/run_context_injected.py 실행 시 결과가 outputs/에 저장된다.
	•	두 결과가 모두 output_schema.json의 주요 필드를 포함한다.
	•	context-injected 결과에서 법령/가이드/사고사례 기반 근거가 더 잘 드러난다.
	•	Readme.md만 보고 다른 사람이 실행 가능하다.

⸻

17. 우선순위 높은 첫 작업 7개

가장 먼저 아래 7개를 수행할 것.
	1.	requirements.txt 정리
	2.	.env.example 작성
	3.	data/prompts/system_prompt.txt 작성
	4.	data/prompts/baseline_prompt.txt 작성
	5.	data/prompts/context_prompt.txt 작성
	6.	src/load_json.py 작성
	7.	src/gemini_client.py 작성

⸻

18. 추가 권장 사항
	•	laws.json, guidelines.json, accident_cases.json 내부 스키마는 가능한 한 통일할 것
	•	KB 문서 수가 적은 현재 단계에서는 파일별 로딩 후 문자열 병합으로 충분함
	•	output schema가 너무 엄격해서 모델이 실패하면, 첫 버전에서는 필수 필드만 강제하고 세부 검증은 후처리로 넘기는 것도 허용
	•	첫 실행 성공을 우선 목표로 하고, 이후 parsing robustness와 comparison 자동화는 2차 작업으로 진행할 것
