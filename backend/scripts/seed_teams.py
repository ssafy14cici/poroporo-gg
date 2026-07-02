"""LCK 10개 팀 데이터를 DB에 초기 삽입(seed)하는 스크립트.

실행 방법 (backend/ 폴더에서):
    source venv/bin/activate
    python -m scripts.seed_teams

`python scripts/seed_teams.py`가 아니라 `python -m scripts.seed_teams`로
실행하는 이유: -m 플래그는 backend/ 폴더를 파이썬 모듈 탐색 경로에 포함시켜서
`from app.xxx import ...` 형태의 절대경로 import가 동작하게 해준다.
단순히 파일을 실행하면 import 경로를 찾지 못해 오류가 발생한다.
"""
import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.team import Team

# 2025 LCK 시즌 10개 팀 데이터.
# 각 항목은 Team 모델의 컬럼과 1:1 대응한다.
# logo_url은 추후 실제 이미지 주소로 교체하면 된다.
LCK_TEAMS = [
    {"name": "T1",                    "code": "T1",  "region": "LCK", "logo_url": None},
    {"name": "Gen.G",                 "code": "GEN", "region": "LCK", "logo_url": None},
    {"name": "Hanwha Life Esports",   "code": "HLE", "region": "LCK", "logo_url": None},
    {"name": "KT Rolster",            "code": "KT",  "region": "LCK", "logo_url": None},
    {"name": "DRX",                   "code": "DRX", "region": "LCK", "logo_url": None},
    {"name": "Dplus KIA",             "code": "DK",  "region": "LCK", "logo_url": None},
    {"name": "Nongshim RedForce",     "code": "NS",  "region": "LCK", "logo_url": None},
    {"name": "OKSavingsBank BRION",   "code": "BRO", "region": "LCK", "logo_url": None},
    {"name": "Kwangdong Freecs",      "code": "KDF", "region": "LCK", "logo_url": None},
    {"name": "BNK FearX",             "code": "BFX", "region": "LCK", "logo_url": None},
]


async def seed():
    # AsyncSessionLocal(): app/database.py에서 만들어둔 세션 팩토리.
    # async with 블록을 빠져나갈 때 자동으로 세션을 닫아준다.
    async with AsyncSessionLocal() as session:
        inserted = 0
        skipped = 0

        for team_data in LCK_TEAMS:
            # 이미 같은 code의 팀이 존재하는지 확인한다.
            # select(Team).where(...) = "SELECT * FROM teams WHERE code = :code"
            existing = await session.execute(
                select(Team).where(Team.code == team_data["code"])
            )
            # .scalar_one_or_none(): 결과가 정확히 1행이면 그 객체를, 없으면 None을 반환.
            if existing.scalar_one_or_none():
                print(f"  이미 존재: {team_data['name']} ({team_data['code']}) — 건너뜀")
                skipped += 1
                continue

            # Team(**team_data): Team 모델 인스턴스를 생성한다.
            # **team_data는 딕셔너리를 키워드 인자로 풀어주는 문법.
            # 즉 Team(name="T1", code="T1", region="LCK", logo_url=None)과 동일.
            team = Team(**team_data)

            # session.add(): 이 객체를 "이번 트랜잭션에 INSERT할 것들" 목록에 추가.
            # 아직 실제로 DB에 쓰이지 않고 메모리에만 있는 상태(pending).
            session.add(team)
            print(f"  추가됨: {team_data['name']} ({team_data['code']})")
            inserted += 1

        # session.commit(): pending 상태의 모든 변경사항을 DB에 한 번에 반영(flush + commit).
        # 이 시점에 실제 INSERT SQL이 실행된다. 중간에 오류가 나면 rollback되어 아무것도 안 들어간다.
        await session.commit()
        print(f"\n완료: {inserted}개 삽입, {skipped}개 건너뜀")


if __name__ == "__main__":
    # asyncio.run(): async 함수를 '여기서 실행'하는 진입점.
    # seed()는 async def이므로 일반 호출(seed())로는 실행되지 않고,
    # 이벤트 루프를 만들어서 그 안에서 실행해야 한다.
    asyncio.run(seed())
