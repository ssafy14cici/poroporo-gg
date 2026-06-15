"""initial schema

Revision ID: fb6f436ed230
Revises:
Create Date: 2026-06-11 12:32:36.784406

이 파일은 "마이그레이션 1건"을 나타낸다.
- upgrade(): `alembic upgrade head` 실행 시 호출되는, DB를 "앞으로" 변경하는 코드.
  여기서는 app/models/*.py에 정의된 5개 테이블(teams, players, matches,
  match_team_stats, predictions)을 처음 생성한다.
- downgrade(): `alembic downgrade -1` 실행 시 호출되는, upgrade()를 되돌리는 코드.
  보통 upgrade와 "정확히 반대 순서"로 작성한다 (FK가 걸린 테이블을 먼저 지워야 하므로).

revision/down_revision은 마이그레이션 파일들을 체인(연결 리스트)으로 엮는 식별자다.
이 파일은 down_revision=None, 즉 "최초" 마이그레이션이라는 뜻이다.
앞으로 모델을 수정하면 `alembic revision --autogenerate -m "설명"`으로
새 마이그레이션 파일이 생성되고, 그 파일의 down_revision이 이 revision('fb6f436ed230')을
가리키게 되어 순서가 이어진다.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fb6f436ed230'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # op.create_table: CREATE TABLE 문을 실행한다.
    # 각 sa.Column(...)은 app/models/team.py의 Team 모델 필드와 1:1로 대응한다.
    op.create_table(
        "teams",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("code", sa.String(length=10), nullable=False),
        sa.Column("region", sa.String(length=20), nullable=False, server_default="LCK"),
        sa.Column("logo_url", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
    )
    # op.create_index: CREATE UNIQUE INDEX 문 실행.
    # 모델에서 unique=True, index=True로 선언한 컬럼(name, code)에 대응한다.
    op.create_index("ix_teams_name", "teams", ["name"], unique=True)
    op.create_index("ix_teams_code", "teams", ["code"], unique=True)

    op.create_table(
        "players",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("summoner_name", sa.String(length=100), nullable=False),
        sa.Column("real_name", sa.String(length=100), nullable=True),
        sa.Column(
            "position",
            sa.Enum("TOP", "JUNGLE", "MID", "ADC", "SUPPORT", name="player_position"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_players_summoner_name", "players", ["summoner_name"])

    op.create_table(
        "matches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("riot_match_id", sa.String(length=100), nullable=True),
        sa.Column("match_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("season", sa.String(length=50), nullable=True),
        sa.Column("week", sa.Integer(), nullable=True),
        sa.Column("patch_version", sa.String(length=20), nullable=True),
        sa.Column(
            "status",
            sa.Enum("SCHEDULED", "COMPLETED", name="match_status"),
            nullable=False,
            server_default="SCHEDULED",
        ),
        sa.Column("team_a_id", sa.Integer(), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("team_b_id", sa.Integer(), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("winner_id", sa.Integer(), sa.ForeignKey("teams.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_matches_riot_match_id", "matches", ["riot_match_id"], unique=True)

    op.create_table(
        "match_team_stats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("match_id", sa.Integer(), sa.ForeignKey("matches.id"), nullable=False),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("damage_per_minute", sa.Float(), nullable=True),
        sa.Column("gold_per_minute", sa.Float(), nullable=True),
        sa.Column("cs_per_minute", sa.Float(), nullable=True),
        sa.Column("turret_kills", sa.Integer(), nullable=True),
        sa.Column("baron_kills", sa.Integer(), nullable=True),
        sa.Column("dragon_kills", sa.Integer(), nullable=True),
        sa.Column("elder_dragon_kills", sa.Integer(), nullable=True),
        sa.Column("vision_score_per_minute", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("match_id", "team_id", name="uq_match_team_stats"),
    )

    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("match_id", sa.Integer(), sa.ForeignKey("matches.id"), nullable=False),
        sa.Column("predicted_winner_id", sa.Integer(), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("win_probability", sa.Float(), nullable=False),
        sa.Column("model_version", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_predictions_match_id", "predictions", ["match_id"])


def downgrade() -> None:
    # upgrade()의 역순으로 제거한다: FK로 다른 테이블을 참조하는 테이블(자식)을
    # 먼저 지워야, 참조당하는 테이블(부모)을 지울 때 FK 제약 위반이 나지 않는다.
    # predictions/match_team_stats -> matches/teams를 참조
    # matches -> teams를 참조
    # players -> teams를 참조
    op.drop_table("predictions")
    op.drop_table("match_team_stats")
    op.drop_table("matches")
    # PostgreSQL의 ENUM은 테이블과 별개의 객체이므로, 그 ENUM을 사용하는
    # 테이블(matches)을 지운 뒤 별도로 DROP TYPE 해줘야 한다.
    sa.Enum(name="match_status").drop(op.get_bind(), checkfirst=False)
    op.drop_table("players")
    sa.Enum(name="player_position").drop(op.get_bind(), checkfirst=False)
    op.drop_table("teams")
