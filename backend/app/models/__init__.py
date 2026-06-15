# 이 파일은 app.models 패키지를 import할 때 각 모델 클래스를 한 번에
# 가져올 수 있도록 모아주는 역할을 한다.
# 예) from app.models import Team, Player, Match ...
#
# Alembic의 migrations/env.py에서도 `from app.models import *`로 이 파일을 통해
# 모든 모델을 Base.metadata에 등록시켜 autogenerate가 테이블을 인식하게 한다.
from app.models.match import Match, MatchStatus, MatchTeamStats
from app.models.player import Player, Position
from app.models.prediction import Prediction
from app.models.team import Team

__all__ = [
    "Team",
    "Player",
    "Position",
    "Match",
    "MatchStatus",
    "MatchTeamStats",
    "Prediction",
]
