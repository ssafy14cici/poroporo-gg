from datetime import datetime

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Prediction(Base):
    """ML 모델이 만든 경기 승부 예측 결과 1건.

    같은 경기에 대해 모델 버전이 바뀔 때마다 새로운 행이 추가될 수 있도록
    설계되어, 시간이 지나며 모델 성능이 어떻게 변하는지 추적할 수 있다.
    """

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)

    # 어떤 경기에 대한 예측인지. index=True -> "이 경기의 예측 목록 조회" 같은
    # WHERE match_id = ... 쿼리가 자주 발생할 것을 고려해 색인 추가.
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"), index=True)

    # 모델이 "이 팀이 이길 것"이라고 예측한 팀.
    predicted_winner_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))

    # 예측 승률 (0.0 ~ 1.0). 예: 0.73 -> 73% 확률로 predicted_winner가 승리할 것으로 예측.
    win_probability: Mapped[float] = mapped_column(Float)

    # 이 예측을 만든 LightGBM 모델의 버전 식별자 (예: "lgbm-v1", "2026-06-01").
    # 모델이 재학습되어 버전이 올라가도 과거 예측 기록을 비교할 수 있게 한다.
    model_version: Mapped[str] = mapped_column(String(50))

    created_at: Mapped[datetime] = mapped_column(server_default="now()")

    # 연관된 Match / 예측 승리팀(Team) 객체로 역참조.
    match: Mapped["Match"] = relationship(back_populates="predictions")
    predicted_winner: Mapped["Team"] = relationship()
