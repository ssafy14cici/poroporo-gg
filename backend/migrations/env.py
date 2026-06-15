# Alembic이 마이그레이션을 실행할 때 가장 먼저 불러오는 "환경설정" 파일.
# `alembic upgrade head`, `alembic revision --autogenerate` 등을 실행하면
# Alembic이 내부적으로 이 파일을 실행한다.
import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

from app.config import settings
from app.database import Base

# app.models의 모든 모델을 import해야 Base.metadata에 테이블 정보가 등록된다.
# (모델 클래스가 한 번도 import되지 않으면 SQLAlchemy가 그 테이블의 존재를 모른다)
# noqa: F401,F403 -> "사용되지 않는 import" 린트 경고를 무시 (이 import는 '등록'이 목적).
from app.models import *  # noqa: F401,F403

# Alembic 설정 객체. alembic.ini의 내용에 접근할 수 있다.
config = context.config

# alembic.ini에는 sqlalchemy.url을 비워두고, 대신 우리 앱의 .env에서 읽은
# settings.database_url을 여기서 주입한다.
# 이렇게 하면 DB 접속 정보를 한 곳(.env)에서만 관리할 수 있다.
config.set_main_option("sqlalchemy.url", settings.database_url)

# alembic.ini의 [loggers] 섹션 설정을 적용해 마이그레이션 실행 로그를 보기 좋게 만든다.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# target_metadata: "코드(모델)가 정의한 이상적인 테이블 구조".
# `alembic revision --autogenerate` 실행 시, 이 metadata와
# 실제 DB의 현재 테이블 구조를 비교해서 차이(diff)만큼의 마이그레이션 코드를 자동 생성한다.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """'오프라인' 모드: DB에 접속하지 않고, 실행할 SQL을 파일/화면으로 출력만 한다.

    예: `alembic upgrade head --sql` 처럼 SQL 스크립트만 뽑아서
    DBA에게 전달하고 싶을 때 사용한다. 이 프로젝트에서는 거의 사용하지 않는다.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    """실제 DB 커넥션을 받아 마이그레이션을 실행하는 '동기' 함수.

    SQLAlchemy의 AsyncConnection.run_sync()는 비동기 커넥션 위에서
    "동기 함수처럼 보이는" 코드를 실행시켜주는 어댑터다.
    Alembic 내부 로직은 동기 방식으로 작성되어 있어, 이 함수를 통해
    비동기 엔진과 연결한다.
    """
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """'온라인' 모드: asyncpg 기반 비동기 엔진으로 실제 DB에 접속해 마이그레이션을 실행한다.

    이 프로젝트는 SQLAlchemy를 async(asyncpg)로만 쓰고 있어서
    psycopg2 같은 동기 드라이버가 없다. 그래서 Alembic 기본 템플릿과 달리
    async_engine_from_config + run_sync 조합을 사용한다.
    """
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        # NullPool: 커넥션을 재사용하지 않고 매번 새로 생성/종료.
        # 마이그레이션은 짧고 드물게 실행되므로 커넥션 풀이 불필요하다.
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    # asyncio.run() -> 비동기 함수(run_async_migrations)를 동기 코드(이 env.py)에서
    # 실행하기 위한 진입점. 새 이벤트 루프를 만들어 그 안에서 실행한다.
    asyncio.run(run_async_migrations())


# Alembic은 명령 실행 시 "오프라인 모드인지"를 자동 판단해 알려준다.
# 우리는 항상 실제 DB에 연결하므로 보통 run_migrations_online()이 호출된다.
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
