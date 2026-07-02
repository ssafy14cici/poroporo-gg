from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TeamResponse(BaseModel):
    """팀 정보를 클라이언트에 반환할 때 사용하는 응답 스키마.

    app/models/team.py의 Team(SQLAlchemy 모델)과 필드 구성이 거의 같지만,
    이건 "API JSON 응답 형태"를 정의하는 별도의 Pydantic 모델이다.
    """

    # model_config: Pydantic 설정.
    # from_attributes=True -> dict가 아니라 SQLAlchemy 모델 인스턴스(team.name 같은
    # 속성 접근 방식)도 그대로 받아서 변환할 수 있게 한다.
    # (Pydantic v1에서는 orm_mode=True 였던 옵션의 v2 이름)
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    code: str
    region: str
    logo_url: str | None
    created_at: datetime
