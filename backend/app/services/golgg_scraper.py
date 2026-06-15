import re

import httpx
# BeautifulSoup: HTML 문자열을 파싱해서 태그/속성을 쉽게 탐색할 수 있게 해주는 라이브러리.
# CSS 선택자 대신 .find(), .find_all() 같은 파이썬스러운 API를 제공한다.
from bs4 import BeautifulSoup

GOLGG_BASE_URL = "https://gol.gg"

# 일부 사이트는 "User-Agent가 없는 요청"(=프로그램이 보낸 요청처럼 보이는 요청)을
# 차단하기 때문에, 일반 브라우저처럼 보이도록 User-Agent 헤더를 직접 지정한다.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
}

# gol.gg의 'page-fullstats' 페이지에는 선수별 스탯이 표(table)의 "행"으로 들어있다.
# 예: 행의 첫 번째 칸이 "DPM"이면, 그 행의 나머지 10칸은 10명(양 팀 5명씩)의 DPM 값이다.
# 아래 딕셔너리는 "gol.gg가 쓰는 행 이름" -> "우리 DB 컬럼명(영문 snake_case)"을 매핑한다.
ADVANCED_STAT_LABELS = {
    "CSM": "cs_per_minute",  # Creep Score per Minute (분당 CS)
    "GPM": "gold_per_minute",  # Gold per Minute (분당 골드)
    "DPM": "damage_per_minute",  # Damage per Minute (분당 챔피언 대상 딜량)
    "VSPM": "vision_score_per_minute",  # Vision Score per Minute (분당 시야 점수)
}


class GolGGScraper:
    """gol.gg(통계 사이트)의 경기 상세 페이지 2곳을 크롤링해 팀별 통계를 모은다.

    gol.gg는 한 경기(game)에 대해 여러 하위 페이지를 제공하는데,
    이 클래스는 그중 두 개를 사용한다.

    1) /game/stats/{id}/page-game/       -> "경기 요약" 페이지
       - 팀별 킬, 타워, 드래곤, 바론 등 "정수 카운트" 위주의 정보가 있음.
    2) /game/stats/{id}/page-fullstats/  -> "선수별 상세 스탯" 페이지
       - DPM/GPM/CSM/VSPM 같은 "분당 비율" 스탯이 선수 단위로 있어서
         팀 합계를 직접 계산해야 함.
    """

    async def _get_soup(self, path: str) -> BeautifulSoup:
        """주어진 경로(path)의 HTML을 가져와 BeautifulSoup 객체로 변환한다.

        매 호출마다 새 AsyncClient를 만드는 이유:
        gol.gg가 동일 커넥션으로 연속 요청을 보내면 가끔 연결을 끊는 경우가 있어,
        매 요청을 독립적인 커넥션으로 보내는 편이 더 안정적이다.
        """
        async with httpx.AsyncClient(
            base_url=GOLGG_BASE_URL, headers=HEADERS, timeout=20.0, follow_redirects=True
        ) as client:
            response = await client.get(path)
            response.raise_for_status()
            # "lxml" 파서는 표준 html.parser보다 빠르고 깨진 HTML에도 비교적 관대하다.
            return BeautifulSoup(response.text, "lxml")

    async def get_match_summary(self, game_id: int) -> dict[str, dict]:
        """'page-game' 요약 페이지에서 팀별 타워/드래곤/바론/장로 드래곤 수를 수집한다.

        이 페이지는 화면을 좌/우 두 칸으로 나눠 각 팀의 정보를 보여주는데,
        HTML에서는 이를 다음과 같이 표현한다.

            <div class="blue-line-header"> <a>팀A 이름</a> - WIN </div>
            <div class="row">  <!-- 이 행(row)에 스탯 아이콘들이 들어있음 -->
              <span class="blue_line"><img alt="Towers"/> 9</span>
              <span class="blue_line"><img alt="Dragons"/> 5</span>
              ...
            </div>

            <div class="red-line-header"> <a>팀B 이름</a> - LOSS </div>
            <div class="row"> ... (red_line 버전) ... </div>

        즉, 한 팀은 "blue-line-header"/"blue_line" 클래스로,
        다른 팀은 "red-line-header"/"red_line" 클래스로 묶여 있다.

        Returns:
            { "팀이름": {"turret_kills": int, "dragon_kills": int,
                         "baron_kills": int, "elder_dragon_kills": int}, ... }
        """
        soup = await self._get_soup(f"/game/stats/{game_id}/page-game/")

        result: dict[str, dict] = {}
        # 두 팀(블루/레드)을 순서대로 처리한다.
        for header_class, line_class in (
            ("blue-line-header", "blue_line"),
            ("red-line-header", "red_line"),
        ):
            # 팀 이름이 들어있는 헤더 div를 찾는다.
            header = soup.find("div", class_=header_class)
            if header is None:
                continue

            # 헤더 안의 <a> 태그 텍스트가 깨끗한 팀명("AOE Esports").
            # <a>가 없으면 헤더 전체 텍스트("AOE Esports- WIN")를 그대로 사용(예외적인 경우 대비).
            team_link = header.find("a")
            team_name = team_link.get_text(strip=True) if team_link else header.get_text(strip=True)

            # 스탯(타워/드래곤/바론 아이콘)이 들어있는 행은 헤더의 "부모 row"의
            # "다음 형제 row"에 위치한다. (HTML 구조상 헤더와 스탯이 서로 다른 div.row)
            stat_row = header.find_parent("div", class_="row").find_next_sibling(
                "div", class_="row"
            )

            result[team_name] = {
                "turret_kills": self._extract_score(stat_row, "Towers", line_class),
                "dragon_kills": self._extract_score(stat_row, "Dragons", line_class),
                "baron_kills": self._extract_score(stat_row, "Nashor", line_class),
                # 장로 드래곤은 별도 숫자 표시가 없고, "Elder dragon" alt를 가진
                # 아이콘이 몇 개 그려져 있는지로 카운트한다 (보통 0 또는 1).
                "elder_dragon_kills": len(
                    stat_row.find_all("img", alt=re.compile("elder", re.I))
                ),
            }

        return result

    async def get_match_advanced_stats(self, game_id: int) -> dict[str, dict]:
        """'page-fullstats' 페이지에서 팀별 CS/Gold/Damage/Vision per minute 합계를 계산한다.

        이 페이지의 표는 "선수 10명(양 팀 5명씩)"이 열(column)이고,
        "스탯 종류(Player, Role, ..., CSM, GPM, ..., DPM, ..., VSPM, ...)"가
        행(row)인 구조다. 즉 표를 가로로 읽어야 한다.

        팀 이름은 표 위쪽 탭 메뉴의 링크(예: title="Supernova vs AOE Esports")에서
        가져온다. 이 title의 앞쪽 팀이 표의 1~5번째 열, 뒤쪽 팀이 6~10번째 열에
        대응한다 (gol.gg가 항상 이 순서로 렌더링함).

        Returns:
            { "팀이름": {"cs_per_minute": float, "gold_per_minute": float,
                         "damage_per_minute": float, "vision_score_per_minute": float}, ... }
        """
        soup = await self._get_soup(f"/game/stats/{game_id}/page-fullstats/")

        # 현재 페이지(page-fullstats)로 연결되는 탭 링크를 찾아 title 속성에서
        # "팀A vs 팀B" 형태의 문자열을 얻는다.
        title_link = soup.find("a", href=re.compile(rf"/{game_id}/page-fullstats/?$"))
        if title_link is None or " vs " not in title_link.get("title", ""):
            raise ValueError(f"gol.gg game {game_id}: team names not found")
        team_a, team_b = (t.strip() for t in title_link["title"].split(" vs ", 1))

        # class="completestats"인 표가 선수별 전체 스탯 표.
        table = soup.find("table", class_="completestats")
        if table is None:
            raise ValueError(f"gol.gg game {game_id}: stats table not found")

        result: dict[str, dict] = {team_a: {}, team_b: {}}
        for row in table.find_all("tr"):
            cells = row.find_all(["th", "td"])
            if not cells:
                continue

            # 각 행의 첫 번째 칸이 스탯 이름(예: "DPM"). 우리가 관심 있는
            # 4개 라벨(CSM/GPM/DPM/VSPM)이 아니면 건너뛴다.
            label = cells[0].get_text(strip=True)
            feature_name = ADVANCED_STAT_LABELS.get(label)
            if feature_name is None:
                continue

            # 나머지 칸(2~11번째 칸)이 10명의 선수별 값.
            values = [self._parse_float(cell.get_text(strip=True)) for cell in cells[1:]]
            if len(values) < 10:
                continue

            # 컬럼 1-5: team_a 선수단, 컬럼 6-10: team_b 선수단.
            # "팀 전체 분당 스탯"은 각 선수의 분당 스탯을 더한 값으로 정의한다.
            result[team_a][feature_name] = round(sum(values[:5]), 2)
            result[team_b][feature_name] = round(sum(values[5:10]), 2)

        return result

    async def get_team_match_stats(self, game_id: int) -> dict[str, dict]:
        """get_match_summary + get_match_advanced_stats 결과를 합쳐서 반환한다.

        최종적으로 사용자가 요청한 8개 ML 피처
        (damage_per_minute, gold_per_minute, cs_per_minute, turret_kills,
          baron_kills, dragon_kills, elder_dragon_kills, vision_score_per_minute)
        가 팀별로 모두 채워진 dict가 만들어진다.

        이 결과를 그대로 MatchTeamStats(team_id=..., **stats) 형태로
        DB에 저장할 수 있다 (team 이름 -> Team.id 매핑은 호출하는 쪽에서 처리).
        """
        summary = await self.get_match_summary(game_id)
        advanced = await self.get_match_advanced_stats(game_id)

        result: dict[str, dict] = {}
        for team_name in advanced:
            # {**a, **b} -> 두 딕셔너리를 합치는 문법. 겹치는 key가 있으면 뒤(b)가 우선.
            result[team_name] = {**summary.get(team_name, {}), **advanced.get(team_name, {})}
        return result

    @staticmethod
    def _extract_score(row, alt_text: str, line_class: str) -> int:
        """스탯 행(row)에서 alt_text(예: "Towers")를 가진 아이콘 옆의 숫자를 추출한다.

        HTML 예시: <span class="blue_line"><img alt="Towers"/> 9</span>
        -> img를 찾고 -> 그 img를 감싸는 <span class="blue_line">을 찾고
        -> 그 span의 텍스트("9")에서 숫자만 정규식으로 뽑아낸다.
        """
        img = row.find("img", alt=alt_text)
        if img is None:
            return 0
        span = img.find_parent("span", class_=line_class)
        if span is None:
            return 0
        match = re.search(r"\d+", span.get_text())
        return int(match.group()) if match else 0

    @staticmethod
    def _parse_float(text: str) -> float:
        """"1,234" 같이 천단위 콤마가 포함된 문자열을 float으로 변환한다.

        숫자로 변환할 수 없는 텍스트(빈 칸, "-" 등)가 들어오면 0.0으로 처리해
        합계 계산 시 예외가 발생하지 않도록 한다.
        """
        try:
            return float(text.replace(",", ""))
        except ValueError:
            return 0.0


# 앱 전체에서 공유하는 단일 인스턴스.
# 다른 모듈에서는 `from app.services.golgg_scraper import golgg_scraper`로 가져다 쓴다.
golgg_scraper = GolGGScraper()
