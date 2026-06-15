from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Team(Base):
    """LCK 프로팀 정보를 담는 테이블 (예: T1, GEN, HLE ...)."""

    # 실제 DB에 생성될 테이블 이름
    __tablename__ = "teams"

    # Mapped[int]: 파이썬 타입 힌트를 그대로 SQLAlchemy 컬럼 타입 추론에 사용한다 (SQLAlchemy 2.0 스타일).
    # primary_key=True -> 기본키(PK), 자동 증가하는 정수 id
    id: Mapped[int] = mapped_column(primary_key=True)

    # 팀 정식 명칭. unique=True -> 같은 이름의 팀이 두 번 들어갈 수 없도록 DB 레벨에서 강제.
    # index=True -> 이 컬럼으로 검색(WHERE name = ...)할 때 빠르게 찾도록 색인 생성.
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)

    # 팀 약어 코드 (예: "T1", "GEN", "DK"). 역시 중복 불가, 검색용 인덱스.
    code: Mapped[str] = mapped_column(String(10), unique=True, index=True)

    # 소속 리그/지역. 기본값은 "LCK"이라 값을 안 넣어도 자동으로 채워짐.
    region: Mapped[str] = mapped_column(String(20), default="LCK")

    # 로고 이미지 URL. `str | None` -> NULL을 허용하는 컬럼 (선택 입력).
    logo_url: Mapped[str | None] = mapped_column(String(255))

    # 레코드 생성 시각. server_default="now()" -> 값을 안 넣으면
    # DB(PostgreSQL)가 INSERT 시점에 현재 시각을 자동으로 채워준다.
    created_at: Mapped[datetime] = mapped_column(server_default="now()")

    # relationship: 실제 DB 컬럼은 아니고, ORM 레벨에서 객체 간 연결을 표현.
    # team.players 로 이 팀에 속한 Player 객체 리스트를 조회할 수 있게 해준다.
    # back_populates="team" -> Player 모델 쪽의 `team` 속성과 양방향으로 연결됨.
    players: Mapped[list["Player"]] = relationship(back_populates="team")
