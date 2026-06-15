# POROPORO.GG

LCK e스포츠 경기 승부예측 서비스.

- **Frontend**: Next.js 14 (App Router, TypeScript, Tailwind CSS)
- **Backend**: FastAPI + SQLAlchemy(Async) + PostgreSQL + Alembic
- **ML**: LightGBM
- **데이터 수집**: LoL Esports API(일정/결과), gol.gg(상세 경기 통계)

## 현재 상태

- ✅ Backend: FastAPI 앱 골격, DB 모델(Team/Player/Match/MatchTeamStats/Prediction), Alembic 마이그레이션, PostgreSQL 연결 완료
- ✅ 데이터 수집: `riot_api.py`(LCK 일정/결과), `golgg_scraper.py`(경기별 통계 8종) 동작 확인
- ⬜ Frontend: `create-next-app` 기본 템플릿 화면만 있음 (실제 페이지 미구현)
- ⬜ 라우터(`/api/matches`, `/api/predictions`)는 아직 빈 응답을 반환하는 스텁
- ⬜ LightGBM 모델 학습/저장 미구현

## 실행 방법

### Backend

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload
```

- http://localhost:8000/docs 에서 자동 생성된 API 문서(Swagger UI) 확인 가능
- http://localhost:8000/health 로 헬스체크

### Frontend

```bash
cd frontend
npm run dev
```

- http://localhost:3000 에서 확인 (현재는 Next.js 기본 시작 화면)

### PostgreSQL

```bash
brew services start postgresql@16   # 이미 로그인 시 자동 시작되도록 등록됨
```

---

## 공부 순서 추천

처음부터 전체를 다 이해하려 하지 말고, 아래 순서대로 "데이터가 흘러가는 길"을 따라가며
하나씩 실행/수정해보는 것을 추천합니다. 모든 파일에 한국어 주석이 달려있으니
주석을 읽으며 진행하세요.

### 1단계 — 설정과 DB 연결 (가장 기초)

1. `backend/.env.example`, `backend/.env` — 환경변수가 뭔지, 왜 분리하는지
2. `backend/app/config.py` — pydantic-settings로 .env를 파이썬 객체로 읽는 법
3. `backend/app/database.py` — SQLAlchemy 비동기 엔진/세션, `get_db()` 의존성 주입

> 여기서 핵심 개념: "설정값은 코드에 박아넣지 않고 .env로 분리한다",
> "DB 커넥션은 매 요청마다 새로 열고 닫는다(세션)".

### 2단계 — DB 모델 (데이터 구조 설계)

`backend/app/models/` 폴더를 아래 순서로:

1. `team.py` — 가장 단순한 모델 (컬럼, PK, unique/index)
2. `player.py` — enum(Position), 외래키(ForeignKey), 1:N 관계(relationship)
3. `match.py` — 한 테이블에서 같은 테이블을 여러 번 참조하는 경우(team_a/team_b/winner),
   ML 피처를 담는 `MatchTeamStats`
4. `prediction.py` — 모델 버전 관리 개념

> 핵심 개념: "ORM 모델 = 파이썬 클래스가 곧 DB 테이블", "관계(relationship)로
> SQL JOIN을 파이썬 객체 접근처럼 쓸 수 있다".

### 3단계 — 마이그레이션 (모델 변경을 DB에 반영하기)

1. `backend/migrations/env.py` — Alembic이 어떻게 우리 모델(Base.metadata)을 인식하는지
2. `backend/migrations/versions/fb6f436ed230_initial_schema.py` — `upgrade()`/`downgrade()`가 실제로 어떤 SQL을 만드는지

실습: 모델에 컬럼을 하나 추가해보고
```bash
alembic revision --autogenerate -m "설명"
alembic upgrade head
```
을 직접 실행해보면 가장 빠르게 이해됩니다.

### 4단계 — FastAPI 앱과 라우터

1. `backend/app/main.py` — FastAPI 앱 생성, CORS, 라우터 등록
2. `backend/app/routers/matches.py`, `predictions.py` — 지금은 빈 스텁

실습: `get_matches()`를 수정해서 `db: AsyncSession = Depends(get_db)`를 받아
`select(Team)`로 팀 목록을 실제로 조회해보기 (SQLAlchemy 2.0 select 문법 공부 포인트).

### 5단계 — 외부 데이터 수집 서비스

1. `backend/app/services/riot_api.py` — httpx로 외부 API 호출, async/await
2. `backend/app/services/golgg_scraper.py` — BeautifulSoup으로 HTML 파싱,
   정규식으로 텍스트에서 숫자 추출

> 핵심 개념: 두 서비스 모두 "어떤 데이터를 가져와서, 우리 DB 모델 형태로
   가공하는가"의 흐름으로 읽으면 이해가 쉽습니다.

### 6단계 — ML 서비스

1. `backend/app/services/ml_service.py` — LightGBM 모델 로드/예측 래퍼 (아직 학습된 모델 없음)

이후 단계(아직 미구현, 직접 만들어볼 영역):
- gol.gg + Riot API로 수집한 데이터를 DB(MatchTeamStats)에 저장하는 배치 스크립트
- 저장된 데이터로 LightGBM 모델 학습 → `backend/ml/`에 모델 파일 저장
- `/api/predictions`에서 `ml_service.predict()`로 실제 예측값 반환
- Frontend: 경기 목록/예측 결과를 보여주는 페이지 (`frontend/app/`)

### 7단계 — Frontend (Next.js)

1. `frontend/app/layout.tsx` — 전체 페이지 레이아웃, 폰트 설정
2. `frontend/app/page.tsx` — 현재는 Next.js 기본 데모 페이지
3. App Router 구조 이해 후, `/api/matches`를 fetch해서 보여주는 페이지로 교체

---

## 참고

- Backend 자동 문서: http://localhost:8000/docs (서버 실행 중일 때)
- 모든 주요 파일에 "왜 이렇게 작성했는지"를 설명하는 한국어 주석이 있습니다.
  코드를 읽다가 막히면 주석을 먼저 확인하세요.
