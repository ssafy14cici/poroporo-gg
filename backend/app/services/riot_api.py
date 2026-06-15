import httpx

# LoL Esports 공식 웹사이트(lolesports.com)가 내부적으로 호출하는 공개 API.
#
# 왜 일반 Riot Developer API(developer.riotgames.com)를 안 쓰는가?
#   -> 그 API는 "개인 소환사/랭크 게임" 데이터(예: 챌린저 솔로랭크 순위)만 제공하고
#      LCK 같은 "프로 경기 일정/결과"는 별도의 e스포츠 전용 API에서만 제공된다.
#   -> esports-api.lolesports.com이 그 e스포츠 전용 API이며,
#      x-api-key 값은 lolesports.com 웹사이트가 브라우저에서 공개적으로 사용하는
#      고정 값으로, 별도 발급 절차 없이 누구나 사용할 수 있다.
ESPORTS_API_BASE_URL = "https://esports-api.lolesports.com/persisted/gw"
ESPORTS_API_KEY = "0TvQnueqKa5mxJntVWt0w4LpLfEkrV1Ta8rQBb9Z"

# LCK 리그를 식별하는 고유 ID.
# getLeagues 엔드포인트(hl=en-US)를 호출하면 모든 리그의 id/slug 목록을 받을 수 있고,
# 그중 slug == "lck"인 항목의 id가 바로 이 값이다.
LCK_LEAGUE_ID = "98767991310872058"


class RiotEsportsClient:
    """LoL Esports 공개 API를 통해 LCK 경기 일정/결과를 조회하는 클라이언트.

    이 클래스의 메서드들은 모두 `async def`로, FastAPI 라우터나 별도의
    배치/크롤링 스크립트에서 `await riot_client.xxx(...)` 형태로 호출한다.
    """

    def __init__(self):
        # 모든 요청에 공통으로 붙는 인증 헤더.
        self.headers = {"x-api-key": ESPORTS_API_KEY}

    async def get_lck_schedule(self, page_token: str | None = None) -> dict:
        """LCK 경기 일정/결과 목록을 조회한다.

        Args:
            page_token: 이전 응답에 포함된 pages.older / pages.newer 토큰.
                        과거 또는 미래 일정을 페이지 단위로 더 가져올 때 사용한다.
                        None이면 "현재 기준 최근 일정"을 반환한다.

        Returns:
            {
              "events": [ {경기 1건 정보...}, ... ],
              "pages": {"older": "<token>", "newer": "<token>"}
            }
            각 event는 startTime, state("completed"/"unstarted" 등),
            match.id, match.teams(팀명/코드/승패) 등을 포함한다.
        """
        # httpx는 dict로 params를 넘기면 자동으로 "?hl=en-US&leagueId=..." 형태의
        # 쿼리스트링으로 인코딩해준다.
        params: dict[str, str] = {"hl": "en-US", "leagueId": LCK_LEAGUE_ID}
        if page_token:
            params["pageToken"] = page_token

        # `async with httpx.AsyncClient() as client:` -> 요청 1번을 위한
        # 임시 HTTP 클라이언트를 만들고, 블록이 끝나면 커넥션을 자동으로 정리한다.
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{ESPORTS_API_BASE_URL}/getSchedule",
                headers=self.headers,
                params=params,
            )
            # 4xx/5xx 응답이면 예외를 발생시켜, 호출한 쪽에서 에러를 인지할 수 있게 한다.
            response.raise_for_status()

            # 응답 JSON은 {"data": {"schedule": {...}}} 형태이므로
            # 실제로 필요한 "schedule" 부분만 꺼내서 반환한다.
            return response.json()["data"]["schedule"]

    async def get_completed_lck_matches(self) -> list[dict]:
        """일정 중 '이미 종료된' 경기만 골라서 반환한다.

        DB에 새로 저장할 경기 결과를 수집할 때, 아직 시작 안 한 경기(state="unstarted")나
        진행 중인 경기를 제외하고 완료된 경기만 필요하기 때문에 이 헬퍼를 둔다.
        """
        schedule = await self.get_lck_schedule()
        return [
            event
            for event in schedule.get("events", [])
            if event.get("state") == "completed" and event.get("type") == "match"
        ]

    async def get_event_details(self, match_id: str) -> dict:
        """특정 경기(match)의 세부 정보를 조회한다.

        get_lck_schedule()의 각 event는 "어느 팀과 어느 팀이 Bo3/Bo5로 만났는지"
        정도의 요약 정보만 담고 있다. 이 메서드를 호출하면 그 매치를 구성하는
        개별 게임(game)들의 id, 상태(state), vod 정보 등 더 자세한 정보를 얻을 수 있다.

        Args:
            match_id: schedule에서 얻은 event["match"]["id"] 값.

        Returns:
            event 정보 dict. event["match"]["games"]에 각 게임별 정보가 들어있다.
        """
        params = {"hl": "en-US", "id": match_id}

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{ESPORTS_API_BASE_URL}/getEventDetails",
                headers=self.headers,
                params=params,
            )
            response.raise_for_status()
            return response.json()["data"]["event"]


# 앱 전체에서 공유하는 단일 인스턴스.
# 다른 모듈에서는 `from app.services.riot_api import riot_client`로 가져다 쓴다.
riot_client = RiotEsportsClient()
