import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MatchStatus(str, enum.Enum):
    """경기 진행 상태."""

    SCHEDULED = "SCHEDULED"  # 예정된 경기 (아직 결과 없음)
    COMPLETED = "COMPLETED"  # 종료된 경기 (winner_id, 통계 등이 채워짐)


class Match(Base):
    """LCK 경기(매치) 1건의 정보.

    A팀 vs B팀의 단일 게임을 의미한다. (Bo3/Bo5의 각 게임마다 1행)
    """

    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(primary_key=True)

    # LoL Esports / gol.gg 등 외부 데이터 소스의 경기 ID를 저장해 중복 수집을 방지.
    # unique=True -> 같은 외부 ID로 두 번 저장되지 않도록 DB가 막아준다.
    # str | None -> 아직 외부 ID를 모르는 상태(직접 등록한 경기)도 허용.
    riot_match_id: Mapped[str | None] = mapped_column(String(100), unique=True, index=True)

    # 경기 시작 시각. DateTime(timezone=True) -> 시간대 정보(UTC 등)를 포함해 저장.
    match_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    # 시즌 표기 (예: "2026 Spring"). 분석/필터링 시 사용.
    season: Mapped[str | None] = mapped_column(String(50))

    # 정규 시즌 몇 주차 경기인지.
    week: Mapped[int | None] = mapped_column(Integer)

    # 경기가 진행된 게임 패치 버전 (예: "14.10"). 패치마다 메타가 달라지므로
    # ML 모델 학습 시 패치별로 데이터를 구분하는 데 활용될 수 있다.
    patch_version: Mapped[str | None] = mapped_column(String(20))

    # 경기 상태. default=MatchStatus.SCHEDULED -> 값을 지정하지 않으면 "예정"으로 시작.
    status: Mapped[MatchStatus] = mapped_column(
        Enum(MatchStatus, name="match_status"), default=MatchStatus.SCHEDULED
    )

    # 대결하는 두 팀. 둘 다 teams.id를 참조하는 FK.
    team_a_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    team_b_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))

    # 승리 팀. 경기 전에는 NULL, 종료 후 채워짐.
    winner_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))

    created_at: Mapped[datetime] = mapped_column(server_default="now()")

    # --- 아래는 relationship (실제 컬럼 아님, ORM 객체 탐색용) ---

    # team_a_id, team_b_id, winner_id가 모두 teams.id를 가리키기 때문에
    # SQLAlchemy가 "어떤 FK로 연결된 관계인지" 자동으로 구분할 수 없다.
    # foreign_keys=[...] 로 각 relationship이 어떤 컬럼을 기준으로 하는지 명시해줘야 한다.
    team_a: Mapped["Team"] = relationship(foreign_keys=[team_a_id])
    team_b: Mapped["Team"] = relationship(foreign_keys=[team_b_id])
    winner: Mapped["Team | None"] = relationship(foreign_keys=[winner_id])

    # 이 경기에 대한 팀별 상세 통계 목록 (보통 2개: A팀, B팀).
    team_stats: Mapped[list["MatchTeamStats"]] = relationship(back_populates="match")

    # 이 경기에 대해 생성된 예측 결과 목록.
    predictions: Mapped[list["Prediction"]] = relationship(back_populates="match")


class MatchTeamStats(Base):
    """gol.gg / Riot API에서 수집한 '경기당 팀별' 통계 (ML 학습용 피처).

    하나의 Match에 대해 팀A 행, 팀B 행 총 2개의 row가 생긴다.
    """

    __tablename__ = "match_team_stats"

    # (match_id, team_id) 조합은 항상 유일해야 한다.
    # -> 같은 경기에 같은 팀의 통계가 두 번 저장되는 것을 DB가 막아준다.
    __table_args__ = (UniqueConstraint("match_id", "team_id", name="uq_match_team_stats"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"))
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))

    # --- 아래 8개 컬럼이 사용자가 요청한 ML 피처들이다 ---
    # 모두 nullable(Optional)로 두어, 일부 통계만 수집된 경기도 저장할 수 있게 함.

    damage_per_minute: Mapped[float | None] = mapped_column(Float)  # 분당 평균 챔피언 대상 딜량 (팀 합)
    gold_per_minute: Mapped[float | None] = mapped_column(Float)  # 분당 골드 획득량 (팀 합)
    cs_per_minute: Mapped[float | None] = mapped_column(Float)  # 분당 CS(미니언 처치) 수 (팀 합)
    turret_kills: Mapped[int | None] = mapped_column(Integer)  # 파괴한 포탑 수
    baron_kills: Mapped[int | None] = mapped_column(Integer)  # 바론 처치 수
    dragon_kills: Mapped[int | None] = mapped_column(Integer)  # 일반 드래곤 처치 수 (장로 포함 총합)
    elder_dragon_kills: Mapped[int | None] = mapped_column(Integer)  # 장로 드래곤 처치 수
    vision_score_per_minute: Mapped[float | None] = mapped_column(Float)  # 분당 시야 점수 (팀 합)

    created_at: Mapped[datetime] = mapped_column(server_default="now()")

    # 이 통계가 속한 경기 / 팀 객체로 역참조.
    match: Mapped["Match"] = relationship(back_populates="team_stats")
    team: Mapped["Team"] = relationship()
