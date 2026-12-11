"""이번 리그 추천 스타터 빌드를 모아 starter-builds.json으로 저장합니다.

출처 (둘 다 robots.txt에서 허용된 경로만 씁니다)
- Mobalytics: 검증된(Verified) 스타터 빌드 목록 (https://mobalytics.gg/poe/starter-builds)
- poe.ninja: 현재 리그에서 실제로 많이 하는 전직 + 스킬 순위
- poedb (https://poedb.tw/kr/): 순위에 나온 스킬·전직의 한국어 이름

PoE 2 목록은 "poe2" 키에 따로 넣습니다.
- Mobalytics PoE 2 스타터 빌드 (https://mobalytics.gg/poe-2/starter-builds, API 루트 필드 poe2)
- poe.ninja PoE 2: 전직 순위만 공개 JSON으로 줍니다 (전직+스킬 순위는 protobuf라 쓰지 않음)
- poe2db (https://poe2db.tw/kr/): 전직·직업 한국어 이름

공식 사이트의 /api/ 경로는 robots.txt에서 자동 수집을 금지하므로 쓰지 않습니다.

Maxroll은 robots.txt에서 자동 수집을 금지하므로 쓰지 않습니다.

한쪽 출처가 실패하면 기존 파일의 해당 부분을 그대로 둡니다.
사용법: python tools/crawl_starter_builds.py [출력 경로]
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_OUT = Path(__file__).resolve().parent.parent / "PoETools.Web" / "wwwroot" / "data" / "starter-builds.json"
USER_AGENT = "PoE-Tools fan site (https://github.com/gomdolit-jeong/PoE-Tools)"

MOBALYTICS_API = "https://mobalytics.gg/api/poe/v1/graphql/query"
MOBALYTICS_PAGE = "https://mobalytics.gg/poe/starter-builds"
MOBALYTICS_QUERY = """query PoeStFilterDocumentContentQuery($input: PoeStructDocumentInputBySlug!) {
  game: poe { documents { structDocumentBySlug(input: $input) { error data { content: contentV2 {
    ... on NgfDocumentStWidgetDocumentsDiscoveryV1 { id data { discovery { ... on NgfUserGeneratedDocumentsDiscovery {
      items { error pageInfo { hasMoreItems cursor total } documents {
        slugifiedName updatedAt
        tags { data { groupSlug name } }
        data { name }
        author { name user { username } }
        favorites { favoritesCount }
      } }
    } } } }
  } } } } }
}"""

NINJA_INDEX = "https://poe.ninja/poe1/api/data/build-index-state"

# PoE 2: 같은 GraphQL 문서 구조에서 루트 필드와 입력 타입 이름만 다릅니다.
MOBALYTICS2_API = "https://mobalytics.gg/api/poe-2/v1/graphql/query"
MOBALYTICS2_PAGE = "https://mobalytics.gg/poe-2/starter-builds"
MOBALYTICS2_QUERY = (MOBALYTICS_QUERY
                     .replace("PoeStFilterDocumentContentQuery", "Poe2StFilterDocumentContentQuery")
                     .replace("PoeStructDocumentInputBySlug", "Poe2StructDocumentInputBySlug")
                     .replace("game: poe {", "game: poe2 {"))
NINJA2_INDEX = "https://poe.ninja/poe2/api/data/build-index-state"
POE2DB_KR = "https://poe2db.tw/kr/"
# poe2db에 문서가 없는 PoE 2 리그의 한글 이름 (카카오게임즈 공지 표기)
# - Forbidden Rites: "패스 오브 엑자일 2: 금단의 의식 업데이트 및 서비스 안내" (poe.kakaogames.com/forum/view-forum/news2)
# - Conquerors of Wraeclast: "12월 12일(토), 패스 오브 엑자일 2가 정식 출시됩니다!" (같은 게시판, "신규 리그, 레이클라스트의 정복자들")
KNOWN_POE2_LEAGUES_KR = {"Forbidden Rites": "금단의 의식", "Conquerors of Wraeclast": "레이클라스트의 정복자들"}

# 빌드 목록에 아직 안 나온 전직도 직업 색을 칠하도록 넣어 둔 기본값 (나머지는 Mobalytics 태그에서 모읍니다)
KNOWN_ASCENDANCY_CLASS = {
    "Titan": "Warrior", "Warbringer": "Warrior", "Smith of Kitava": "Warrior",
    "Invoker": "Monk", "Acolyte of Chayula": "Monk",
    "Deadeye": "Ranger", "Pathfinder": "Ranger",
}

# 공식 패치 노트 게시판 (robots.txt에서 허용된 경로). 가장 최근 "Content Update 3.xx.0" 글 제목에서 리그 이름을 읽습니다.
PATCH_NOTES_FORUM = "https://www.pathofexile.com/forum/view-forum/patch-notes"
POEDB_KR = "https://poedb.tw/kr/"
OG_TITLE = re.compile(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"')

# 카카오게임즈 한국 공식 패치 노트 게시판 (robots.txt의 User-agent * 허용). 같은 버전 글 제목에서 한글 리그 이름을 읽습니다.
PATCH_NOTES_FORUM_KR = "https://poe.kakaogames.com/forum/view-forum/patch-notes"
SEASON_TITLE_KR = re.compile(r"(\d+\.\d+)\.0\s*(?:—|--|-)\s*패스 오브 엑자일:\s*([^<\n]+?)\s*<")

SEASON_TITLE = re.compile(r"Content Update (\d+\.\d+)\.0\s*(?:—|--|-)\s*Path of Exile:\s*([^<\n]+?)\s*<")


def fetch_json(req: urllib.request.Request, tries: int = 3) -> dict:
    # 일시적인 네트워크 오류는 잠깐 쉬었다가 다시 시도합니다.
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                return json.load(res)
        except urllib.error.URLError:
            if attempt == tries:
                raise
            time.sleep(3 * attempt)
    raise AssertionError("unreachable")


def post_json(url: str, body: dict) -> dict:
    return fetch_json(urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"content-type": "application/json", "user-agent": USER_AGENT},
    ))


def get_json(url: str) -> dict:
    return fetch_json(urllib.request.Request(url, headers={"user-agent": USER_AGENT}))


def get_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"user-agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read().decode("utf-8", errors="replace")


def crawl_season(previous: dict | None = None) -> dict:
    page = get_text(PATCH_NOTES_FORUM)
    m = SEASON_TITLE.search(page)
    if not m:
        raise RuntimeError("패치 노트 게시판에서 리그 이름을 찾지 못했습니다")
    season = {"version": m.group(1), "name": html.unescape(m.group(2)).strip(), "source": PATCH_NOTES_FORUM}

    # 한글 이름: 한국 게시판에 같은 버전 글이 아직 없거나 읽지 못하면, 같은 버전이었던 기존 한글 이름을 둡니다.
    try:
        kr = {v: html.unescape(n).strip() for v, n in SEASON_TITLE_KR.findall(get_text(PATCH_NOTES_FORUM_KR))}
        if season["version"] in kr:
            season["korean"] = kr[season["version"]]
    except Exception as e:
        print(f"  한글 리그 이름 못 읽음: {e}")
    if "korean" not in season and previous and previous.get("version") == season["version"] and previous.get("korean"):
        season["korean"] = previous["korean"]
    return season


def mobalytics_page(widget_id: str | None, cursor: str | None,
                    api: str = MOBALYTICS_API, query: str = MOBALYTICS_QUERY) -> list[dict]:
    variables: dict = {"input": {"slug": "starter-builds"}}
    if widget_id is not None:
        variables["input"]["widgetsOverride"] = [{
            "widgetID": widget_id,
            "NgfDocumentStWidgetDocumentsDiscoveryV1": {
                "name": None, "sortBy": None, "publishedTimeframe": None, "tags": None, "cursor": cursor,
            },
        }]
    result = post_json(api, {"query": query, "variables": variables})
    if result.get("errors"):
        raise RuntimeError(result["errors"][0].get("message"))
    content = result["data"]["game"]["documents"]["structDocumentBySlug"]["data"]["content"]
    # 빌드 목록이 들어 있는 위젯만 남깁니다.
    return [c for c in content if c and (c.get("data") or {}).get("discovery", {}).get("items")]


def crawl_mobalytics(limit: int = 40, api: str = MOBALYTICS_API, query: str = MOBALYTICS_QUERY,
                     page: str = MOBALYTICS_PAGE, profile: str = "https://mobalytics.gg/poe/profile") -> dict:
    widgets = mobalytics_page(None, None, api, query)
    if not widgets:
        raise RuntimeError("빌드 목록 위젯을 찾지 못했습니다")
    widget = widgets[0]
    widget_id = widget["id"]
    items = widget["data"]["discovery"]["items"]

    builds: list[dict] = []
    while True:
        for doc in items["documents"]:
            tags: dict[str, list[str]] = {}
            for tag in doc["tags"]["data"]:
                tags.setdefault(tag["groupSlug"], []).append(tag["name"])
            username = ((doc.get("author") or {}).get("user") or {}).get("username")
            builds.append({
                "name": doc["data"]["name"].strip(),
                "class": (tags.get("class") or [None])[0],
                "ascendancy": (tags.get("ascendancy") or [None])[0],
                "patch": (tags.get("patch") or [None])[0],
                "author": (doc.get("author") or {}).get("name"),
                "favorites": (doc.get("favorites") or {}).get("favoritesCount", 0),
                "updatedAt": doc.get("updatedAt"),
                "url": f"{profile}/{username}/builds/{doc['slugifiedName']}" if username else page,
            })
        page_info = items["pageInfo"]
        if not page_info["hasMoreItems"] or len(builds) >= limit:
            break
        widgets = [w for w in mobalytics_page(widget_id, page_info["cursor"], api, query) if w["id"] == widget_id]
        if not widgets:
            break
        items = widgets[0]["data"]["discovery"]["items"]

    return {"source": page, "builds": builds[:limit]}


def is_season_league(league_name: str, season_name: str | None) -> bool:
    """poe.ninja 리그 이름(예: Allflame)의 단어가 이번 리그 이름(예: Curse of the Allflame)에 들어 있는지"""
    if not season_name:
        return False
    words = [w for w in re.split(r"\W+", league_name) if len(w) > 2]
    return any(w.lower() in season_name.lower() for w in words)


def crawl_ninja(season_name: str | None = None) -> dict:
    leagues = get_json(NINJA_INDEX)["leagueBuilds"]
    # 챌린지 리그(소프트코어)만 봅니다. 같은 리그의 SSF·Ruthless보다 일반 트레이드 리그가 캐릭터가 가장 많습니다.
    challenge = [l for l in leagues if l.get("category") == 0 and not l.get("hardcore") and l.get("statistics")]

    # 1) 이번 리그 통계가 생겼으면 그것을 씁니다. 새 리그 초반에는 지난 리그가 아직 '진행 중'으로 남아 있고
    #    캐릭터 수도 더 많아서, 이름으로 먼저 찾아야 이번 리그로 넘어갑니다.
    # 2) 아직 없으면 진행 중인 리그 중 가장 큰 리그(보통 지난 리그)를 씁니다.
    season = [l for l in challenge if is_season_league(l["leagueName"], season_name)]
    current = [l for l in challenge if l.get("status") == 1]
    candidates = season or current
    if not candidates:
        raise RuntimeError("통계가 있는 리그를 찾지 못했습니다")
    league = max(candidates, key=lambda l: l.get("total", 0))
    return {
        "source": f"https://poe.ninja/poe1/builds/{league['leagueUrl']}",
        "league": league["leagueName"],
        "leagueUrl": league["leagueUrl"],
        "characters": league.get("total", 0),
        "top": [
            {
                "ascendancy": s["class"],
                "skill": s["skill"],
                "percentage": round(s["percentage"], 2),
                "trend": s.get("trend", 0),
            }
            for s in league.get("statistics", [])
        ],
    }


def crawl_korean_names(data: dict, known: dict, base: str = POEDB_KR) -> dict:
    """순위에 나온 스킬·전직의 한국어 이름을 poedb에서 찾습니다. 이미 아는 이름은 다시 받지 않습니다."""
    names = dict(known)
    wanted = set()
    for t in (data.get("ninja") or {}).get("top", []):
        wanted.update(n for n in (t.get("skill"), t.get("ascendancy")) if n)
    for b in (data.get("mobalytics") or {}).get("builds", []):
        if b.get("ascendancy"):
            wanted.add(b["ascendancy"])
        # PoE 2는 직업 이름도 한글로 보여 줍니다 (PoE 1 직업은 뽑기 목록에 있음).
        if base == POE2DB_KR and b.get("class"):
            wanted.add(b["class"])
    # PoE 2 리그 이름 (poe2db 문서 제목, 예: Runes of Aldur → 알두르의 룬)
    if base == POE2DB_KR and (data.get("season") or {}).get("name"):
        wanted.add(data["season"]["name"])
    for name in sorted(wanted - names.keys()):
        try:
            korean = ""
            # 하이픈이 든 이름은 문서 주소가 밑줄로 바뀌기도 합니다 (예: Master-at-Arms → Master_at_Arms).
            for slug in dict.fromkeys([name.replace(" ", "_"), re.sub(r"[ -]", "_", name)]):
                m = OG_TITLE.search(get_text(base + urllib.parse.quote(slug)))
                korean = html.unescape(m.group(1)).strip() if m else ""
                if re.search(r"[가-힣]", korean):
                    break
            # 한글이 없으면 (번역 없음·없는 페이지) 저장하지 않습니다.
            if re.search(r"[가-힣]", korean):
                names[name] = korean
            time.sleep(0.5)
        except Exception as e:
            print(f"  한국어 이름 못 찾음: {name} - {e}")
    return names


def patch_initials(builds: list[dict]) -> tuple[str, str] | None:
    """가장 새 패치 태그(예: "0.5.5 FR")의 버전과 리그 머리글자"""
    best = None
    for b in builds:
        m = re.match(r"(\d+(?:\.\d+)+)\s+(\w+)", b.get("patch") or "")
        if m:
            key = tuple(int(x) for x in m.group(1).split("."))
            if best is None or key > best[0]:
                best = (key, m.group(1), m.group(2))
    return (best[1], best[2]) if best else None


def initials(name: str) -> str:
    return "".join(w[0] for w in re.split(r"\W+", name) if w).lower()


def crawl_ninja2(patch: tuple[str, str] | None) -> dict:
    leagues = get_json(NINJA2_INDEX)["leagueBuilds"]
    # 진행 중인(status 0) 일반 챌린지 리그(소프트코어, SSF 아님)만 봅니다.
    challenge = [l for l in leagues
                 if l.get("category") == 0 and l.get("status") == 0 and not l.get("hardcore")
                 and l.get("statistics") and not l["leagueName"].upper().startswith("SSF")]
    if not challenge:
        raise RuntimeError("통계가 있는 리그를 찾지 못했습니다")
    # PoE 2는 정규 리그와 이벤트 리그가 함께 열려 있어서, 가장 새 패치 태그의 머리글자(FR = Forbidden Rites)로 고릅니다.
    # 못 찾으면 poe.ninja 목록의 첫 리그(가장 최근 리그)를 씁니다.
    matched = [l for l in challenge if patch and initials(l["leagueName"]) == patch[1].lower()]
    league = (matched or challenge)[0]
    return {
        "source": f"https://poe.ninja/poe2/builds/{league['leagueUrl']}",
        "league": league["leagueName"],
        "leagueUrl": league["leagueUrl"],
        "characters": league.get("total", 0),
        "version": patch[0] if matched else None,
        "top": [
            {
                "ascendancy": s["class"],
                "skill": None,
                "percentage": round(s["percentage"], 2),
                "trend": s.get("trend", 0),
            }
            for s in league.get("statistics", [])
        ],
    }


def crawl_poe2db_league(tag_initials: str) -> str:
    """poe2db 첫 화면의 "<리그>_league"(도전하기) 링크 중 머리글자가 패치 태그(CoW 등)와 같은 리그 이름"""
    page = get_text(POE2DB_KR)
    names = {n.replace("_", " ") for n in re.findall(r'href="(?:/kr/)?([A-Za-z_]+)_league"', page)}
    matched = sorted(n for n in names if initials(n) == tag_initials.lower())
    if not matched:
        raise RuntimeError(f"poe2db에서 '{tag_initials}' 리그를 찾지 못했습니다")
    return matched[0]


def crawl_poe2(previous: dict) -> dict:
    """PoE 2 목록. 한쪽이 실패하면 기존 값을 둡니다."""
    data = dict(previous)
    ok = 0
    try:
        data["mobalytics"] = crawl_mobalytics(api=MOBALYTICS2_API, query=MOBALYTICS2_QUERY, page=MOBALYTICS2_PAGE,
                                              profile="https://mobalytics.gg/poe-2/profile")
        ok += 1
        print("poe2 mobalytics: OK")
    except Exception as e:
        print(f"poe2 mobalytics: 실패 - {e} (기존 데이터 유지)")
    patch = patch_initials((data.get("mobalytics") or {}).get("builds", []))
    try:
        ninja = crawl_ninja2(patch)
        version = ninja.pop("version")
        data["ninja"] = ninja
        if version:
            data["season"] = {"version": version, "name": ninja["league"], "source": ninja["source"]}
        ok += 1
        print("poe2 ninja: OK")
    except Exception as e:
        print(f"poe2 ninja: 실패 - {e} (기존 데이터 유지)")

    # 새 리그 첫날처럼 poe.ninja에 아직 이번 리그 통계가 없으면, 리그 이름은 poe2db에서 찾습니다.
    # (그동안 순위는 지난 리그 것을 두고, 화면에서 지난 리그라고 알려 줍니다.)
    season = data.get("season") or {}
    if patch and initials(season.get("name") or "") != patch[1].lower():
        try:
            name = crawl_poe2db_league(patch[1])
            data["season"] = {"version": patch[0], "name": name, "source": POE2DB_KR + name.replace(" ", "_")}
            print(f"poe2 season: poe2db에서 찾음 - {name}")
        except Exception as e:
            print(f"poe2 season: 실패 - {e} (기존 데이터 유지)")
    if ok == 0:
        raise RuntimeError("PoE 2 출처가 모두 실패했습니다")

    # 전직 → 직업 (poe.ninja 순위 색을 직업별로 칠하려고). 빌드 목록에 나온 짝을 계속 모아 둡니다.
    pairs = {**KNOWN_ASCENDANCY_CLASS, **(previous.get("ascendancyClass") or {})}
    for b in (data.get("mobalytics") or {}).get("builds", []):
        if b.get("ascendancy") and b.get("class"):
            pairs[b["ascendancy"]] = b["class"]
    data["ascendancyClass"] = pairs
    try:
        known = {**KNOWN_POE2_LEAGUES_KR, **(previous.get("koreanNames") or {})}
        data["koreanNames"] = crawl_korean_names(data, known, POE2DB_KR)
        print(f"poe2 koreanNames: {len(data['koreanNames'])}개")
    except Exception as e:
        print(f"poe2 koreanNames: 실패 - {e}")

    # 리그 한글 이름 (못 찾으면 영어 그대로)
    season = data.get("season")
    if season and (data.get("koreanNames") or {}).get(season["name"]):
        season["korean"] = data["koreanNames"][season["name"]]
    return data


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    previous = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    data = dict(previous)
    ok = 0

    crawlers = (
        ("season", lambda: crawl_season(previous.get("season"))),
        ("mobalytics", crawl_mobalytics),
        ("ninja", lambda: crawl_ninja((data.get("season") or {}).get("name"))),
    )
    for key, crawl in crawlers:
        try:
            data[key] = crawl()
            ok += 1
            print(f"{key}: OK")
        except Exception as e:  # 한쪽이 실패해도 다른 쪽은 갱신합니다.
            print(f"{key}: 실패 - {e} (기존 데이터 유지)")

    try:
        data["koreanNames"] = crawl_korean_names(data, previous.get("koreanNames") or {})
        print(f"koreanNames: {len(data['koreanNames'])}개")
    except Exception as e:
        print(f"koreanNames: 실패 - {e}")

    try:
        data["poe2"] = crawl_poe2(previous.get("poe2") or {})
        ok += 1
    except Exception as e:
        print(f"poe2: 실패 - {e} (기존 데이터 유지)")

    if ok == 0:
        print("모든 출처가 실패해서 파일을 바꾸지 않습니다.")
        return 1

    data["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"저장: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
