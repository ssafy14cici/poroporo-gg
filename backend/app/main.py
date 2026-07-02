from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import matches, predictions, teams

# FastAPI 애플리케이션의 진입점(entry point).
# uvicorn app.main:app 명령으로 이 app 객체를 실행한다.
# title/version은 자동 생성되는 API 문서(/docs, /redoc)에 표시된다.
app = FastAPI(title="POROPORO.GG API", version="0.1.0")

# CORS(Cross-Origin Resource Sharing) 설정.
# 브라우저는 기본적으로 다른 출처(origin)의 API 요청을 차단하는데,
# 프론트엔드(http://localhost:3000)에서 백엔드(다른 포트)로 요청을 보내려면
# 이 미들웨어로 "허용된 origin"을 명시해줘야 한다.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,  # 허용할 프론트엔드 주소 목록 (.env의 CORS_ORIGINS)
    allow_credentials=True,  # 쿠키/인증 정보를 포함한 요청 허용
    allow_methods=["*"],  # GET, POST, PUT, DELETE 등 모든 HTTP 메서드 허용
    allow_headers=["*"],  # 모든 요청 헤더 허용
)

# 라우터(router) 등록: 기능별로 분리된 엔드포인트 묶음을 앱에 연결한다.
# prefix가 붙으므로 matches.router 안의 "/"는 실제로 "/api/matches/"가 된다.
# tags는 /docs(Swagger UI)에서 엔드포인트를 그룹으로 묶어 보여주는 라벨 역할만 한다.
app.include_router(teams.router, prefix="/api/teams", tags=["teams"])
app.include_router(matches.router, prefix="/api/matches", tags=["matches"])
app.include_router(predictions.router, prefix="/api/predictions", tags=["predictions"])


@app.get("/health")
async def health_check():
    """서버가 살아있는지 확인하는 헬스체크 엔드포인트.

    배포 환경(예: Docker, 로드밸런서)에서 주기적으로 이 경로를 호출해
    서버가 정상 응답하는지 모니터링하는 용도로 사용된다.
    """
    return {"status": "ok"}
