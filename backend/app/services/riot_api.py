import httpx

from app.config import settings

RIOT_BASE_URL = "https://kr.api.riotgames.com"


class RiotAPIClient:
    def __init__(self):
        self.headers = {"X-Riot-Token": settings.riot_api_key}

    async def get_lck_matches(self):
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{RIOT_BASE_URL}/lol/league/v4/entries/CHALLENGER/RANKED_SOLO_5x5",
                headers=self.headers,
            )
            response.raise_for_status()
            return response.json()


riot_client = RiotAPIClient()
