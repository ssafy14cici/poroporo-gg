# APIRouter: 엔드포인트들을 기능 단위로 묶어주는 FastAPI 도구.
# main.py에서 app.include_router(teams.router, prefix="/api/teams")로 등록되어
# 아래 "/"와 "/{team_id}"는 실제로 "/api/teams/", "/api/teams/{team_id}"가 된다.
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Team
from app.schemas.team import TeamResponse

router = APIRouter()


@router.get("/", response_model=list[TeamResponse])
async def get_teams(db: AsyncSession = Depends(get_db)):
    """전체 팀 목록을 조회한다.

    Depends(get_db) -> 요청마다 app.database.get_db()가 만들어주는
    AsyncSession을 자동으로 주입받는다 (의존성 주입).

    select(Team) -> "SELECT * FROM teams"에 대응하는 SQLAlchemy 2.0 문법.
    await db.execute(...) -> 실제로 DB에 쿼리를 보내고 결과를 받아온다.
    .scalars().all() -> 결과 행(Row)들에서 Team 객체만 꺼내 리스트로 변환.

    response_model=list[TeamResponse] -> 반환값을 TeamResponse 형태의
    리스트로 직렬화(JSON 변환)하도록 FastAPI에 알려준다.
    """
    result = await db.execute(select(Team).order_by(Team.id))
    teams = result.scalars().all()
    return teams


@router.get("/{team_id}", response_model=TeamResponse)
async def get_team(team_id: int, db: AsyncSession = Depends(get_db)):
    """특정 팀 1건을 id로 조회한다.

    db.get(Team, team_id) -> Primary Key로 단건 조회할 때 쓰는 축약 메서드.
    "SELECT * FROM teams WHERE id = :team_id"와 동일한 효과.

    팀이 없으면 HTTPException(404)을 발생시켜 FastAPI가 자동으로
    {"detail": "..."} 형태의 404 응답을 만들어준다.
    """
    team = await db.get(Team, team_id)
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    return team
