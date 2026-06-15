# pydantic-settings: .env 파일이나 환경변수를 자동으로 읽어서
# 타입이 보장된 파이썬 객체로 만들어주는 라이브러리.
# (예: DATABASE_URL=... 문자열 -> settings.database_url 로 접근 가능)
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """앱 전역에서 사용하는 설정값 모음.

    각 속성 이름은 .env 파일의 키와 대소문자 무관하게 매칭된다.
    예) .env의 DATABASE_URL -> 아래 database_url 필드에 자동 주입됨
    """

    # PostgreSQL 접속 주소. SQLAlchemy의 비동기 드라이버(asyncpg)를 사용하므로
    # "postgresql+asyncpg://유저:비밀번호@호스트:포트/DB이름" 형식이어야 한다.
    database_url: str

    # Riot Games 개발자 포털에서 발급받은 API 키.
    # riot_api.py 등에서 외부 API 호출 시 인증 헤더로 사용된다.
    riot_api_key: str

    # 현재 실행 환경 구분 (development / production 등). 기본값 development.
    app_env: str = "development"

    # JWT 토큰 서명, 세션 암호화 등에 사용할 비밀 키.
    # 실제 운영에서는 추측 불가능한 랜덤 문자열로 반드시 교체해야 한다.
    secret_key: str

    # CORS 허용 origin 목록을 콤마(,)로 구분한 문자열로 저장.
    # 예: "http://localhost:3000,https://poroporo.gg"
    cors_origins: str = "http://localhost:3000"

    # pydantic-settings 동작 설정.
    # env_file=".env" -> 현재 작업 디렉토리의 .env 파일을 읽어온다.
    model_config = {"env_file": ".env"}

    @property
    def cors_origins_list(self) -> list[str]:
        """cors_origins 문자열을 콤마 기준으로 분리해 리스트로 변환.

        FastAPI의 CORSMiddleware는 allow_origins에 리스트를 요구하기 때문에
        문자열 그대로 넘길 수 없어 이 property를 통해 변환한다.
        """
        return [o.strip() for o in self.cors_origins.split(",")]


# 앱 전체에서 공유하는 단일 설정 인스턴스 (싱글턴처럼 사용).
# 다른 모듈에서는 `from app.config import settings` 로 가져다 쓴다.
settings = Settings()
