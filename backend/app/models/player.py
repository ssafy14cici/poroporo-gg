import enum
from datetime import datetime

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Position(str, enum.Enum):
    """LoL의 5개 포지션(라인).

    `str, enum.Enum`을 함께 상속하면 Position.TOP == "TOP" 처럼
    문자열과도 비교/직렬화가 가능해져 API 응답(JSON)으로 보내기 편하다.
    """

    TOP = "TOP"
    JUNGLE = "JUNGLE"
    MID = "MID"
    ADC = "ADC"
    SUPPORT = "SUPPORT"


class Player(Base):
    """LCK 소속 선수 정보."""

    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)

    # ForeignKey("teams.id") -> teams 테이블의 id 컬럼을 참조하는 외래키(FK).
    # 즉, 이 선수가 어느 팀에 속해있는지를 나타낸다 (1:N 관계의 N쪽).
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))

    # 인게임에서 사용하는 소환사명(닉네임). 검색 빈도가 높을 것으로 예상되어 index 설정.
    summoner_name: Mapped[str] = mapped_column(String(100), index=True)

    # 실명은 비공개일 수 있으므로 선택 입력(nullable).
    real_name: Mapped[str | None] = mapped_column(String(100))

    # Enum(Position, ...) -> DB에 'TOP','JUNGLE' 등의 문자열 값만 저장되도록 제약.
    # name="player_position" -> PostgreSQL에 ENUM 타입을 만들 때 사용할 타입 이름.
    position: Mapped[Position] = mapped_column(Enum(Position, name="player_position"))

    created_at: Mapped[datetime] = mapped_column(server_default="now()")

    # 이 선수가 속한 Team 객체. player.team.name 처럼 접근 가능.
    # Team.players 와 양방향(back_populates)으로 연결되어 있다.
    team: Mapped["Team"] = relationship(back_populates="players")
