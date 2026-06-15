# APIRouter: 엔드포인트들을 기능 단위로 묶어주는 FastAPI 도구.
# main.py에서 app.include_router(matches.router, prefix="/api/matches")로 등록되어
# 아래 "/"는 실제로 "/api/matches/"가 된다.
from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def get_matches():
    """경기 목록 조회 (현재는 임시 빈 배열을 반환하는 스텁).

    TODO: DB(Match 모델)에서 실제 경기 목록을 조회해 반환하도록 구현 필요.
    예시 형태:
        db: AsyncSession = Depends(get_db)
        result = await db.execute(select(Match))
        matches = result.scalars().all()
    """
    return {"matches": []}
