MVP 구현 TODO (실행 우선순위 기준)

목적
- Baseline vs Context-injected 비교 실험을 재현 가능하게 완성한다.
- 차이는 KB 주입 여부만 유지하고, 나머지 입력/모델/설정은 고정한다.

현재 상태 (2026-03-27 기준)
- 구현 완료: P0(1~7), P1(9~11), P2(12~13)
- 남은 작업: 8번 스모크 테스트(의존성 설치 후 실제 API 호출 검증)
- 블로커: `google-genai` 설치를 위한 네트워크/권한 승인 필요

---

P0. 첫 실행 성공에 필요한 필수 작업 (크리티컬 패스)

[x] 1) 환경/설정 고정
- [x] `requirements.txt` 작성 (`google-genai`, `python-dotenv` 포함)
- [x] `.env.example` 갱신: `GEMINI_API_KEY`, `GEMINI_MODEL`(옵션) 명시
- [x] `src/config.py` 작성:
- 경로 상수(`data/input`, `data/kb`, `data/output`, `data/prompts`, `outputs`)
- 모델 기본값(예: `gemini-2.5-pro`), `temperature=0.2`, `max_output_tokens`
- `.env` 로드 및 API 키 누락 예외

[x] 2) 프롬프트 파일 3종 작성
- [x] `data/prompts/system_prompt.txt`
- 역할/금지사항/한국어/JSON-only/output schema 준수 규칙 명시
- [x] `data/prompts/baseline_prompt.txt`
- 입력 JSON만 사용, 외부 지식 추정 금지 명시
- [x] `data/prompts/context_prompt.txt`
- KB 근거 사용, `legal_and_guideline_basis` 반영 명시

[x] 3) 데이터 로더 구현
- [x] `src/load_json.py` 작성:
- 공통 `load_json(path)` + 입력/출력스키마/KB 로더
- 파일 누락/JSON decode 오류 메시지 명확화

[x] 4) 프롬프트 빌더 구현
- [x] `src/build_prompt.py` 작성:
- 시스템 프롬프트 로드
- input/output_schema 문자열 직렬화
- KB 직렬화(`title`, `source_name`, `summary`, `keywords` 중심)
- `build_baseline_prompt(...)`, `build_context_prompt(...)`

[x] 5) Gemini 클라이언트 구현
- [x] `src/gemini_client.py` 작성:
- 클라이언트 초기화 및 단일 호출 함수
- generation config 적용(모델/temperature/max tokens 동일 고정)
- 네트워크/API 예외 처리

[x] 6) 결과 저장/파싱 구현
- [x] `src/save_output.py` 작성:
- raw 저장: `outputs/baseline_result_raw.txt`, `outputs/context_result_raw.txt`
- parsed JSON 저장: `outputs/baseline_result.json`, `outputs/context_result.json`
- 파싱 실패 시 raw는 반드시 저장 + 에러/경고 출력

[x] 7) 실행 스크립트 구현
- [x] `src/run_baseline.py`
- input + output_schema 로드 → baseline prompt → Gemini 호출 → 저장
- [x] `src/run_context_injected.py`
- input + kb + output_schema 로드 → context prompt → Gemini 호출 → 저장

[ ] 8) 스모크 테스트 (필수)  # blocked: Gemini API 429(quota exhausted)
- [ ] baseline 실행 성공 및 결과 파일 생성 확인
- [ ] context-injected 실행 성공 및 결과 파일 생성 확인
- [ ] 두 실행에서 모델/temperature/max tokens 동일 확인
- [ ] 출력이 JSON 객체 하나로 나오는지 확인

---

P1. 품질/비교 자동화 (완성도 향상)

[x] 9) 최소 스키마 검증 추가
- [x] required top-level key 존재 확인
- [x] 누락 시 경고 출력(실패로 중단하지 않고 결과는 저장)

[x] 10) comparison 문서 자동 생성
- [x] `outputs/comparison.md` 생성:
- 파일 경로, 응답 길이 차이
- `legal_and_guideline_basis` 존재 여부
- `priority_risks`/`immediate_actions`/`self_inspection_checklist` 개수

[x] 11) 내구성 보강
- [x] JSON fence/불필요 텍스트 섞인 응답 후처리(가능한 범위)
- [x] context 실행 시 KB 파일 누락 시 즉시 실패 처리

---

P2. 문서화/재현성 마무리

[x] 12) `Readme.md` 작성
- 프로젝트 목적, lightweight RAG 범위, 제외 범위
- 디렉토리 구조/입력/KB/출력 파일 역할
- 실행 방법(환경변수, 설치, baseline/context 실행 명령)
- 결과 저장 위치와 비교 포인트

[x] 13) 실행 예시 정리
- [x] 성공/실패 케이스 로그 예시 간단 추가
- [x] 문제 해결 가이드(API key 누락, JSON 파싱 실패 등)

---

완료 기준 (최종 체크)
- [ ] `python src/run_baseline.py` 실행 시 `outputs/`에 결과 저장
- [ ] `python src/run_context_injected.py` 실행 시 `outputs/`에 결과 저장
- [ ] 두 결과가 output schema 주요 필드를 포함
- [ ] context 결과가 법령/가이드/사고사례 근거를 더 풍부하게 제시
- [ ] `Readme.md`만 보고 제3자가 재현 가능

실행 원칙
- 첫 목표는 “첫 실행 성공”
- 이후 “파싱 안정성/비교 자동화”를 2차로 강화
