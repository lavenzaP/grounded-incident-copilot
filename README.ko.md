# Grounded Incident Copilot

[English README](README.md)

민감한 로그를 마스킹하고, 로컬 런북을 검색해 구조화된 분석 결과를 만드는 근거 기반 인시던트 분류 앱입니다. 모든 처리 단계를 검토할 수 있도록 공개합니다.

![Grounded Incident Copilot 데모](docs/demo.png)

작지만 운영 환경을 고려해 만든 AI 애플리케이션입니다. 일반적인 챗봇 데모에서 빠지기 쉬운 신뢰 경계, 출처 표시, 결정론적 대체 경로, 데이터 저장, 평가, 운영 변경 전 사람의 승인 절차를 구현했습니다.

## 이 프로젝트가 보여주는 것

- Python과 FastAPI를 사용한 API 설계 및 자동 생성 OpenAPI 문서
- 직접 확인할 수 있는 런북 모음을 활용한 검색 증강 분석
- Pydantic 구조화 출력과 OpenAI Responses API 선택적 연동
- 검색이나 모델 호출 전에 비밀 정보와 이메일 주소 마스킹
- SQLite 저장소와 순수 JavaScript 기반 사용자 인터페이스
- 마스킹, 검색, 분석, 저장 과정을 확인할 수 있는 추적 데이터
- 검색, 심각도, 출처 표시 품질을 검증하는 회귀 평가
- Docker 및 GitHub Actions 기반 실행·배포 경로

## 로컬 실행

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

<http://127.0.0.1:8000>을 여세요. API 문서는 <http://127.0.0.1:8000/docs>에서 확인할 수 있습니다.

기본 `demo` 공급자는 항상 같은 결과를 반환하며 API 키가 필요하지 않습니다. 모델 연동 모드와 동일하게 마스킹, 검색, 출처 표시, 저장, 추적, 평가 경로를 거칩니다.

## 선택 사항: OpenAI 모드

API 키가 의도치 않게 사용되지 않도록 공급자를 명시적으로 설정하세요.

```powershell
$env:AI_PROVIDER = "openai"
$env:OPENAI_MODEL = "gpt-5.6-luna"
$env:OPENAI_API_KEY = "your-key"
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

`OPENAI_MODEL`은 변경할 수 있습니다. 이 릴리스 작성 시점에는 `gpt-5.6-luna`가 구조화 출력을 지원하는 비용 효율형 GPT-5.6 모델이므로 기본값으로 사용합니다. `.env` 파일이나 API 키를 커밋하지 마세요.

## 아키텍처

```mermaid
flowchart LR
    A[인시던트 로그] --> B[비밀 정보 마스킹]
    B --> C[BM25 런북 검색]
    C --> D[구조화 분석]
    D --> E[출처와 추적 데이터]
    E --> F[(SQLite)]
    D -. 선택 사항 .-> G[OpenAI Responses API]
    D --> H[결정론적 대체 분석]
```

이 앱은 복구 작업을 직접 실행하지 않습니다. 범위가 제한된 확인 절차만 제안하며, 모든 결과에 사람의 승인이 필요하다고 표시합니다.

## 평가

단위·API 테스트와 소규모 골든 데이터셋 평가를 실행합니다.

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python scripts\evaluate.py
```

상위 3개 검색 결과에 예상 런북이 없거나, 심각도가 틀리거나, 결과에 출처가 없으면 평가가 실패합니다. 검사 가능한 평가 사례는 [`data/evals.json`](data/evals.json)에서 확인할 수 있습니다.

2026-07-21 기준 결과:

| 검사 항목 | 결과 |
| --- | --- |
| 검색 hit@3 | 6/6 (100%) |
| 심각도 정확도 | 6/6 (100%) |
| 출처 표시율 | 6/6 (100%) |
| 단위·API 테스트 | 4/4 통과 |

## API

| 메서드 | 경로 | 용도 |
| --- | --- | --- |
| `GET` | `/api/health` | 공급자 및 런북 상태 확인 |
| `POST` | `/api/analyze` | 마스킹, 검색, 분석, 추적, 저장 |
| `GET` | `/api/incidents` | 최근 분석 목록 조회 |
| `GET` | `/api/incidents/{id}` | 저장된 분석 한 건 조회 |

## 보안 경계

- 요청 필드마다 명시적인 크기 제한을 적용합니다.
- 검색이나 모델 입력 전에 자격 증명, Bearer 토큰, 비밀번호 형태의 값, 이메일 주소를 마스킹합니다.
- 모델 프롬프트에서 로그와 런북을 신뢰할 수 없는 데이터로 명시합니다.
- 모델 출력은 스키마로 검증하며, OpenAI 호출에 실패하면 결정론적 분석기로 대체합니다.
- 출처 경로는 모델이 만들지 않고 로컬 검색 결과에서 가져옵니다.
- 브라우저에 제한적인 Content Security Policy와 프레임 보호 헤더를 적용합니다.
- 분석기는 운영 도구나 셸 명령을 실행할 수 없습니다.

## 범위

5개 런북으로 구성된 데모이므로 벡터 데이터베이스 대신 설명 가능한 로컬 BM25 검색을 사용합니다. 문서가 늘어나 실제 검색 누락이 측정될 때만 임베딩이나 하이브리드 검색을 추가하면 됩니다. 인증, 다중 사용자 테넌시, 자동 복구는 이 포트폴리오의 의도적인 범위 밖입니다.

## 라이선스

MIT — [LICENSE](LICENSE)를 확인하세요.
