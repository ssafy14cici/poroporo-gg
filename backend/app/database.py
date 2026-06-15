# SQLAlchemy의 비동기(Async) 기능: FastAPI(비동기 프레임워크)와 함께 쓰기 위해
# 동기(sync) 방식이 아닌 async/await 기반의 엔진/세션을 사용한다.
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

# 데이터베이스 연결을 관리하는 핵심 객체 (커넥션 풀을 내부적으로 가지고 있음).
# settings.database_url 예: postgresql+asyncpg://postgres:password@localhost:5432/poroporo_gg
# echo=False -> 실행되는 모든 SQL을 콘솔에 출력하지 않음 (디버깅 시 True로 바꾸면 SQL 로그가 보임)
engine = create_async_engine(settings.database_url, echo=False)

# 매 요청마다 새로운 DB 세션(트랜잭션 단위)을 만들어주는 팩토리.
# - AsyncSession: async/await로 쿼리를 실행할 수 있는 세션 클래스
# - expire_on_commit=False: commit 이후에도 이미 조회한 객체의 속성 값을
#   계속 사용할 수 있게 함 (기본값 True면 commit 후 접근 시 재조회가 발생)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    """모든 ORM 모델(Team, Player, Match 등)이 상속받는 기본 클래스.

    SQLAlchemy는 이 클래스를 상속한 모델들을 자동으로 인식해서
    Base.metadata에 테이블 정의를 모아둔다. (Alembic 마이그레이션이 이 metadata를 참조)
    """

    pass


async def get_db():
    """FastAPI 의존성 주입(Dependency Injection)용 함수.

    라우터 함수에서 `db: AsyncSession = Depends(get_db)` 형태로 사용하면,
    요청마다 새 세션을 열어주고 요청이 끝나면 자동으로 닫아준다.

    `async with`는 컨텍스트 매니저 문법으로, 블록을 빠져나갈 때
    (정상 종료든 예외든) session.close()가 자동 호출되도록 보장한다.
    `yield`는 이 함수를 "제너레이터"로 만들어, FastAPI가
    session을 라우터에 넘겨준 뒤 응답 처리가 끝나면 다시 이 함수로 돌아와
    나머지(세션 정리) 코드를 실행하게 한다.
    """
    async with AsyncSessionLocal() as session:
        yield session
