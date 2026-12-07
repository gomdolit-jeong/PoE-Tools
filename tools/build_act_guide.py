"""액트 가이드 데이터(깨는 순서대로 정리)를 만들어 PoETools.Web/wwwroot/data/act-guide.json 에 저장합니다.

출처 (사실만 씁니다. 공략 문장은 가져오지 않습니다)
- 지역·보스·영구 보상·퀘스트(종류·보상·설명): 한국어판 액트 문서의 표
  - PoE 2: poe2db.tw/kr/Act_1 ~ Act_4, Act_6(막간 이야기 셋을 묶은 문서)
  - PoE 1: poedb.tw/kr/Act_1 ~ Act_10
- 깨는 순서
  - PoE 2: poe2db.tw/us 액트·막간 문서의 커뮤니티 위키 공략 제목(h2) 순서와 각 제목의 "Bosses/Quests" 링크
    (위키 문장은 CC BY-NC-SA라서 순서·링크만 씁니다)
  - PoE 1: exile-leveling(https://github.com/HeartofPhos/exile-leveling, MIT)의 common/data/routes/act-N.txt
    리그 시작 경로({enter}·{waypoint}·{logout}·{kill}·Hand in {quest})와 areas.json·quests.json(영어 이름)
퀘스트는 마지막으로 나오는 곳(끝내거나 보고하는 곳)에, 지역 표의 영구 보상은 그 보스를 잡는 곳(없으면 처음 가는 곳)에 붙입니다.
경로에 없는 지역·퀘스트는 액트 끝의 "경로 밖" 목록으로 남깁니다.

손으로 쓴 공략·레이아웃 팁은 tools/act_guide_tips.json ("poe2/The_Riverbank" 또는 액트별 "poe1/a6/The_Coast": "팁") 에서 처음 가는 곳에 붙입니다.
사용법: python tools/build_act_guide.py
"""

from __future__ import annotations

import html
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "PoETools.Web" / "wwwroot" / "data" / "act-guide.json"
TIPS = Path(__file__).resolve().parent / "act_guide_tips.json"
USER_AGENT = "PoE-Tools fan site (https://github.com/gomdolit-jeong/PoE-Tools)"

POE2 = "https://poe2db.tw/kr/"
POE1 = "https://poedb.tw/kr/"
POE2_US = "https://poe2db.tw/us/"
LEVELING = "https://raw.githubusercontent.com/HeartofPhos/exile-leveling/main/common/data/"
# exile-leveling 경로의 #ifdef 중 켜 둘 것: 리그 시작(선택 지역 포함), 도적은 모두 처치, 도서관 퀘스트
ROUTE_FLAGS = {"LEAGUE_START", "BANDIT_KILL", "LIBRARY"}
# 막간 이야기는 poe2db에 Act_6 한 문서로 묶여 있어서, 막간 문서의 지역 목록으로 나눕니다.
INTERLUDES = [
    ("Interlude_Curse_of_Holten", "홀튼의 저주"),
    ("Interlude_The_Stolen_Barya", "도둑맞은 바르야"),
    ("Interlude_Doryanis_Contingency", "도리아니의 비상 대책"),
]

# 퀘스트 종류 → 화면 표시. 없는 종류(리그 기믹 MasterQuest, 은신처 등)는 버립니다.
KINDS = {"Normal": "required", "Optional": "optional", "Labyrinth": "ascend", "Important": "ascend"}
# 퀘스트 아이콘이 리그 기믹(의식·바알 침입·탐험·환영 등)이면 Normal이어도 캠페인 필수가 아니라서 따로 묶습니다.
LEAGUE_ICON = re.compile(r"QuestIcons/(?:Four/)?(?:Ritual|VaalIncursion|Expedition|MapBoss|PrecursorTower|Delirium|Abyss|TrialOfTheAncestors|Endgame|TropicalIslandHideout|Deepwater)")

# 퀘스트 보상 중 영구 능력치로 보는 문구. 지역 표의 보상(보스 처치·성소 등)은 모두 영구 보상입니다.
PERM = re.compile(r"패시브 스킬 포인트|정점|정신력 \+|저항 \+|생명력 최대치|최대 생명력")


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        text = response.read().decode("utf-8")
    time.sleep(0.5)  # 사이트에 부담을 덜 줍니다.
    return text


def clean(fragment: str) -> str:
    """HTML 조각 → 한 줄 글자 (<br>은 " · ")."""
    text = re.sub(r"<br\s*/?>", " · ", fragment)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+%", "%", text)
    return re.sub(r"(?:\s*·\s*)+$", "", text).strip(" ·")


def english(slug: str) -> str:
    return urllib.request.unquote(slug).replace("_", " ").strip()


def norm(name: str) -> str:
    """이름 비교용: 영문·숫자만 소문자로, 앞의 The는 뺍니다 ("Lioneye's Watch" = "Lioneyes_Watch")."""
    text = re.sub(r"[^a-z0-9]", "", html.unescape(urllib.request.unquote(name)).lower())
    return text[3:] if text.startswith("the") else text


def area_table(page: str) -> str:
    start = page.find("<table")
    end = page.find("</table>", start)
    return page[start:end] if start >= 0 else ""


def parse_areas(page: str, bosses: dict[str, str] | None = None) -> list[dict]:
    """bosses를 주면 보스 칸의 링크(영어 문서 이름 → 한글 이름)를 모읍니다."""
    zones = []
    for row in re.findall(r"<tr>(.*?)</tr>", area_table(page), re.S):
        cells = re.findall(r"<td>(.*?)</td>", row, re.S)
        if len(cells) < 3:
            continue
        links = re.findall(r'<a class="WorldAreas"[^>]*href="([^"]+)">([^<]+)</a>', cells[0])
        if not links:
            continue
        levels = re.findall(r"\d+", re.sub(r"<[^>]+>", " ", cells[1]))
        icons = cells[1]
        zone = {
            "slug": links[0][0],
            "ko": " · ".join(html.unescape(k) for _, k in links),
            "en": " · ".join(english(s) for s, _ in links),
            "level": "~".join(dict.fromkeys(levels)) if levels else "",
            "town": "town24" in icons or "TownPin" in icons,
            "waypoint": "waypoint24" in icons or "WaypointIcon" in icons,
            "bosses": [],
            "rewards": [],
            "points": [],
        }
        boss_cell = cells[2]
        if bosses is not None:
            for slug, name in re.findall(r'<a [^>]*href="/kr/([^"]+)">([^<]+)</a>', boss_cell):
                bosses.setdefault(norm(english(slug)), html.unescape(name))
        contents = re.findall(r'<div class="">(.*?)</div>(?=<div class=""|$)', boss_cell, re.S)
        if contents:
            # PoE 2: 지도 아이콘 줄마다 보스·상자·볼거리와 영구 보상이 붙어 있습니다.
            for block in contents:
                icon = re.search(r"WorldMapContent([A-Za-z]+)", block)
                kind = icon.group(1) if icon else ""
                mod = re.search(r'<span class="explicitMod">\((.*)\)</span>', block, re.S)
                name = clean(block[: mod.start()] if mod else block)
                if not name:
                    continue
                if kind.startswith("Boss") or kind == "ActBoss":
                    zone["bosses"].append({"ko": name, "act": kind == "ActBoss"})
                else:
                    zone["points"].append(name)
                if mod:
                    # 칸(div) 하나가 고를 수 있는 보상 하나입니다. 칸 안의 줄은 함께 받습니다.
                    choices = []
                    for box in re.split(r'<div class="d-inline-block[^"]*">', mod.group(1)):
                        lines = [clean(x) for x in re.split(r"<br\s*/?>|\n", box)]
                        lines = [x for x in lines if x and "보스 얼굴" not in x]
                        if lines:
                            choices.append(", ".join(lines))
                    if choices:
                        text = " / ".join(choices)
                        zone["rewards"].append({"source": name, "text": text, "choice": len(choices) > 1})
        else:
            # PoE 1: 보스 이름 링크만 있습니다.
            names = [html.unescape(n) for n in re.findall(r"<a [^>]*>([^<]+)</a>", boss_cell)]
            zone["bosses"] = [{"ko": n, "act": False} for n in dict.fromkeys(names)]
        if not zone["rewards"]:
            del zone["rewards"]
        if not zone["points"]:
            del zone["points"]
        zones.append(zone)
    return zones


def parse_quests(page: str) -> list[dict]:
    quests: dict[str, dict] = {}
    for block in re.split(r'<div class="col">', page)[1:]:
        title = re.search(r'<div><a class="Quest"[^>]*href="([^"]+)">([^<]+)</a></div>', block)
        if not title:
            continue
        props = re.findall(r'<div class="property">(.*?)</div>', block, re.S)
        kind = KINDS.get(clean(props[0]) if props else "")
        if kind is None:
            continue
        if LEAGUE_ICON.search(block):
            kind = "league"
        reward = next((clean(p)[len("보상:"):].strip() for p in props if clean(p).startswith("보상:")), "")
        desc = re.search(r'<div class="implicitMod">(.*?)</div>', block, re.S)
        slug = title.group(1)
        quest = quests.setdefault(slug, {"slug": slug, "ko": html.unescape(title.group(2)), "kind": kind, "reward": "", "desc": ""})
        # 같은 퀘스트가 단계별로 여러 번 나옵니다. 보상·설명은 처음 나온 것을 씁니다.
        if reward and not quest["reward"]:
            quest["reward"] = reward
        if desc and not quest["desc"]:
            quest["desc"] = clean(desc.group(1))
    result = []
    for q in quests.values():
        q["perm"] = bool(q["reward"] and PERM.search(q["reward"]))
        if not q["reward"]:
            del q["reward"]
        if not q["desc"]:
            del q["desc"]
        result.append(q)
    return result


def load_tips() -> dict[str, str]:
    return json.loads(TIPS.read_text(encoding="utf-8")) if TIPS.exists() else {}


def zone_index(zones: list[dict]) -> dict[str, dict]:
    """영어 이름 → 지역. 한 줄에 묶인 지역(수용소 하층 · 상층)은 이름마다 같은 지역을 가리킵니다."""
    index = {}
    for zone in zones:
        for name in zone["en"].split(" · "):
            index.setdefault(norm(name), zone)
    return index


def visit(zone: dict, group: str | None = None) -> dict:
    return {"zone": zone, "group": group, "bosses": [], "quests": [], "notes": []}


# ---------- PoE 2: poe2db 위키 공략 제목 순서 ----------

def poe2_visits(us_page: str, zones: list[dict], group: str | None = None) -> list[dict]:
    index = zone_index(zones)
    start = us_page.find("Community Wiki")
    visits: list[dict] = []
    for section in re.split(r"<h2[^>]*>", us_page[start:])[1:]:
        heading = clean(section[: section.find("</h2>")])
        name = re.sub(r"\(.*?\)", "", heading)
        name = re.sub(r"^\s*Return to\s+", "", name, flags=re.I)
        zone = index.get(norm(name))
        if zone is None:
            # "The Mausoleum"처럼 줄여 쓴 제목은 본문의 첫 지역 링크로 찾습니다.
            link = re.search(r'class="WorldAreas"[^>]*href="([^"]+)"', section)
            zone = index.get(norm(english(link.group(1)))) if link else None
        if zone is None:
            print(f"  ! 지역을 못 찾은 공략 제목: {heading}")
            continue
        v = visit(zone, group)
        quests = re.search(r"<li>\s*Quests?:(.*?)</li>", section, re.S)
        if quests:
            v["quests"] = re.findall(r'class="Quest"[^>]*href="([^"]+)"', quests.group(1))
        bosses = re.search(r"<li>\s*Bosses?:(.*?)</li>", section, re.S)
        if bosses:
            for slug, name, after in re.findall(r'<a [^>]*href="/us/([^"]+)">([^<]+)</a>([^<]*)', bosses.group(1)):
                v["bosses"].append((english(slug), "Optional" in after))
        visits.append(v)
    return visits


# ---------- PoE 1: exile-leveling 리그 시작 경로 ----------

def route_lines(text: str) -> list[str]:
    """#ifdef/#ifndef/#endif를 ROUTE_FLAGS로 풀고 #sub·#section 줄은 버립니다."""
    keep, stack = [], []
    for raw in text.splitlines():
        line = raw.strip()
        flag = re.match(r"#(ifdef|ifndef)\s+(\w+)", line)
        if flag:
            on = (flag.group(2) in ROUTE_FLAGS) == (flag.group(1) == "ifdef")
            stack.append(on)
            continue
        if line.startswith("#endif"):
            stack.pop()
            continue
        if line.startswith("#") or not all(stack):
            continue
        keep.append(line)
    return keep


def poe1_visits(act_no: int, route: str, areas: dict, el_quests: dict, zones: list[dict]) -> list[dict]:
    index = zone_index(zones)
    visits: list[dict] = []
    current = f"1_{act_no}_1" if act_no == 1 else None
    portal = None
    pending: list[dict] = [visit(index[norm(areas[current]["name"])])] if current else []

    def go(area_id: str) -> None:
        nonlocal current
        if area_id == current or area_id not in areas:
            return
        current = area_id
        area = areas[area_id]
        zone = index.get(norm(area["name"])) if area.get("act") == act_no else None
        if zone is None:
            return  # 다른 액트·전투 구역(arena)은 앞 지역에 이어 붙입니다.
        if pending and pending[-1]["zone"] is zone:
            return
        pending.append(visit(zone))

    for line in route_lines(route):
        for kind, arg in re.findall(r"\{(\w+)(?:\|([^}]*))?\}", line):
            if kind in ("enter", "area") or (kind == "waypoint" and arg):
                go(arg)
            elif kind == "logout" and current:
                go(areas[current]["parent_town_area_id"])
            elif kind == "portal":
                if arg == "set":
                    portal = current
                elif current and areas[current].get("is_town_area") and portal:
                    go(portal)
                elif current:
                    go(areas[current]["parent_town_area_id"])
            elif not pending:
                continue
            elif kind == "kill":
                pending[-1]["bosses"].append((arg, False))
            elif kind == "quest":
                quest = el_quests.get(arg.split("|")[0])
                if quest:
                    pending[-1]["quests"].append(quest["name"])
            elif kind == "trial":
                pending[-1]["notes"].append("미궁 시험(Trial of Ascendancy) 장소 찾기")
            elif kind == "ascend":
                pending[-1]["quests"].append("@ascend")
                pending[-1]["notes"].append({"normal": "군주의 미궁 도전", "cruel": "잔혹 미궁 도전", "merciless": "무자비 미궁 도전"}.get(arg, "미궁 도전"))
    visits.extend(pending)
    return visits


# ---------- 공통: 방문 목록 → 화면용 단계 ----------

def page_quest_areas(base: str, slug: str) -> list[str]:
    """퀘스트 문서의 단계 목록에 붙은 진행 지역(Area:) 이름들, 단계 순서대로."""
    try:
        page = fetch(base + slug)
    except Exception as error:  # 문서가 없으면 이름·설명으로 찾습니다.
        print(f"  ! 퀘스트 문서를 못 받음: {slug} ({error})")
        return []
    return [html.unescape(a).strip() for a in re.findall(r'Area: <span class="MapPins">([^<]+)</span>', page)]


def page_monster_name(base: str, name: str) -> str | None:
    """보스 문서의 한글 이름 (Area 표에 링크가 없는 보스용)."""
    try:
        page = fetch(base + urllib.request.quote(name.replace(" ", "_")))
    except Exception:
        return None
    found = re.search(r'<div class="itemName[^"]*">\s*<span class="lc">([^<]+)</span>', page)
    return html.unescape(found.group(1)).strip() if found else None


def build_act(act_id: str, title: str, zones: list[dict], quests: list[dict], visits: list[dict],
              bosses: dict[str, str], tips: dict[str, str], game: str, base: str) -> dict:
    by_name = {norm(english(q["slug"])): q for q in quests}
    by_name.update({norm(q["slug"]): q for q in quests})
    ascend = [q for q in quests if q["kind"] == "ascend"]

    def find_quest(name: str) -> dict | None:
        if name == "@ascend":
            return ascend[0] if ascend else None
        return by_name.get(norm(name))

    # 퀘스트는 마지막으로 나오는 방문(끝내거나 보고하는 곳)에 붙입니다.
    last: dict[str, int] = {}
    for i, v in enumerate(visits):
        for name in v["quests"]:
            q = find_quest(name)
            if q:
                last[q["slug"]] = i

    def boss_ko(name: str) -> str:
        key = norm(name)
        if key not in bosses:
            bosses[key] = page_monster_name(base, name) or name
        return bosses[key]

    visited = {v["zone"]["slug"] for v in visits}
    by_ko = {}
    for zone in zones:
        for name in zone["ko"].split(" · "):
            by_ko[name] = zone
    extra_quest_zone: dict[str, list[dict]] = {}

    def last_visit(zone: dict) -> int:
        return max(i for i, v in enumerate(visits) if v["zone"]["slug"] == zone["slug"])

    # 순서 자료에 없는 퀘스트(리그 콘텐츠 제외)는 퀘스트 문서의 단계별 진행 지역 중 마을이 아닌 마지막 지역에,
    # 그것도 없으면 이름·설명에 나오는 보스·지역 이름 중 가장 나중에 가는 곳에 붙입니다.
    # 그 지역이 경로에 없으면 "경로 밖 지역" 쪽에 붙입니다.
    for q in quests:
        if q["slug"] in last or q["kind"] == "league":
            continue
        areas = [by_ko[a] for a in page_quest_areas(base, q["slug"]) if a in by_ko]
        areas = [z for z in areas if not z["town"]]
        target = areas[-1] if areas else None
        if target is None:
            text = q["ko"] + " " + q.get("desc", "")
            for zone in zones:
                if q["ko"] in [b["ko"] for b in zone.get("bosses", [])] or any(n in text for n in zone["ko"].split(" · ")):
                    if zone["slug"] not in visited:
                        target = zone  # 경로 밖 지역이 나오면 그쪽이 맞을 가능성이 큽니다.
                        break
                    if target is None or last_visit(zone) > last_visit(target):
                        target = zone
        if target is None:
            continue
        if target["slug"] in visited:
            # 그 지역에 여러 번 가면, 퀘스트에 나오는 보스를 잡는 방문을 고르고 없으면 마지막 방문
            text = q["ko"] + " " + q.get("desc", "")
            tries = [i for i, v in enumerate(visits) if v["zone"]["slug"] == target["slug"]]
            fights = [i for i in tries if any(boss_ko(n) in text or n in text for n, _ in visits[i]["bosses"])]
            i = (fights or tries)[-1]
            last[q["slug"]] = i
            visits[i]["quests"].append(q["slug"])
        else:
            extra_quest_zone.setdefault(target["slug"], []).append(q)

    def tip_for(slug: str) -> str | None:
        # 같은 지역이 다른 액트에 다시 나오면(PoE 1 액트 1·6 해안 등) "게임/액트/지역" 키가 먼저입니다.
        return tips.get(f"{game}/{act_id}/{slug}") or tips.get(f"{game}/{slug}")

    steps, seen = [], set()
    reward_done: set[tuple[str, str]] = set()
    first_visit = {}
    for i, v in enumerate(visits):
        first_visit.setdefault(v["zone"]["slug"], i)
    for i, v in enumerate(visits):
        zone = v["zone"]
        slug = zone["slug"]
        act_bosses = {b["ko"] for b in zone.get("bosses", []) if b.get("act")}
        step = {
            "zone": slug, "ko": zone["ko"], "en": zone["en"], "level": zone["level"],
            "town": zone["town"], "waypoint": zone["waypoint"], "revisit": slug in seen,
        }
        if v["group"]:
            step["group"] = v["group"]
        # 한글 이름을 못 찾은 것(경로의 "Everything" 같은 묶음 이름)은 뺍니다.
        names = [n for n in dict.fromkeys(boss_ko(n) for n, _ in v["bosses"]) if not n.isascii()]
        optional = {boss_ko(n) for n, o in v["bosses"] if o}
        if names:
            step["bosses"] = [{"ko": n, "optional": n in optional, "act": n in act_bosses} for n in names]
        placed = [find_quest(n) for n in v["quests"]]
        placed = [q for q in dict.fromkeys(q["slug"] for q in placed if q) if last.get(q) == i]
        if placed:
            step["quests"] = [next(q for q in quests if q["slug"] == s) for s in placed]
        notes = [n for n in dict.fromkeys(v["notes"]) if isinstance(n, str)]
        if notes:
            step["notes"] = notes
        # 지역 표의 영구 보상: 보상 이름과 같은 보스를 여기서 잡으면 여기, 아니면 그 지역에 처음 가는 곳
        rewards = []
        for r in zone.get("rewards", []):
            key = (slug, r["source"])
            if key in reward_done:
                continue
            here = r["source"] in names
            later = any(r["source"] in [boss_ko(n) for n, _ in w["bosses"]] for w in visits[i + 1:] if w["zone"] is zone)
            if here or (first_visit[slug] == i and not later):
                rewards.append(r)
                reward_done.add(key)
        if rewards:
            step["rewards"] = rewards
        if slug not in seen:
            if zone.get("points"):
                step["points"] = zone["points"]
            if tip_for(slug):
                step["tip"] = tip_for(slug)
        # 할 일이 없는 다시 방문(지나가기·마을 왕복)은 빼서 깨는 순서만 남깁니다.
        busy = any(k in step for k in ("bosses", "quests", "rewards", "notes"))
        if slug not in seen or busy:
            steps.append(step)
        seen.add(slug)

    extra_zones = []
    for zone in zones:
        if zone["slug"] in seen:
            continue
        extra = {k: zone[k] for k in ("zone", "ko", "en", "level", "town", "waypoint") if k in zone}
        extra["zone"] = zone["slug"]
        if zone.get("bosses"):
            extra["bosses"] = [{"ko": b["ko"], "optional": True, "act": b.get("act", False)} for b in zone["bosses"]]
        if zone.get("rewards"):
            extra["rewards"] = zone["rewards"]
        if tip_for(zone["slug"]):
            extra["tip"] = tip_for(zone["slug"])
        if zone["slug"] in extra_quest_zone:
            extra["quests"] = extra_quest_zone[zone["slug"]]
        extra_zones.append(extra)
    in_extra = {q["slug"] for qs in extra_quest_zone.values() for q in qs}
    extra_quests = [q for q in quests if q["slug"] not in last and q["slug"] not in in_extra]
    placed_count = len(last)
    print(f"  {title}: 단계 {len(steps)}, 경로에 붙인 퀘스트 {placed_count}/{len(quests)}, 경로 밖 지역 {len(extra_zones)}")
    return {"id": act_id, "title": title, "steps": steps, "extraZones": extra_zones, "extraQuests": extra_quests}


def kr_act(base: str, page_name: str, bosses: dict[str, str]) -> tuple[list[dict], list[dict]]:
    page = fetch(base + page_name)
    zones = parse_areas(page, bosses)
    quests = parse_quests(page)
    print(f"{page_name}: 지역 {len(zones)}, 퀘스트 {len(quests)}")
    return zones, quests


def poe2() -> list[dict]:
    tips, acts = load_tips(), []
    for n in range(1, 5):
        bosses: dict[str, str] = {}
        zones, quests = kr_act(POE2, f"Act_{n}", bosses)
        visits = poe2_visits(fetch(POE2_US + f"Act_{n}"), zones)
        acts.append(build_act(f"a{n}", f"액트 {n}", zones, quests, visits, bosses, tips, "poe2", POE2))
    bosses = {}
    zones, quests = kr_act(POE2, "Act_6", bosses)
    visits = []
    for page_name, name in INTERLUDES:
        visits += poe2_visits(fetch(POE2_US + page_name), zones, name)
    acts.append(build_act("interlude", "막간 이야기", zones, quests, visits, bosses, tips, "poe2", POE2))
    return acts


def poe1() -> list[dict]:
    tips, acts = load_tips(), []
    areas = json.loads(fetch(LEVELING + "json/areas.json"))
    el_quests = json.loads(fetch(LEVELING + "json/quests.json"))
    for n in range(1, 11):
        bosses: dict[str, str] = {}
        zones, quests = kr_act(POE1, f"Act_{n}", bosses)
        visits = poe1_visits(n, fetch(LEVELING + f"routes/act-{n}.txt"), areas, el_quests, zones)
        acts.append(build_act(f"a{n}", f"액트 {n}", zones, quests, visits, bosses, tips, "poe1", POE1))
    return acts


def main() -> None:
    data = {
        "source": "poe2db.tw·poedb.tw 한국어판 액트 표, 순서는 poe2db 위키 공략 제목·exile-leveling 경로 (" + time.strftime("%Y-%m-%d") + ")",
        "games": [
            {"id": "poe1", "name": "PoE 1", "acts": poe1()},
            {"id": "poe2", "name": "PoE 2", "acts": poe2()},
        ],
    }
    for game in data["games"]:
        steps = sum(len(a["steps"]) for a in game["acts"])
        placed = sum(len(s.get("quests", [])) for a in game["acts"] for s in a["steps"])
        if steps < 50 or placed < 30 or any(len(a["steps"]) < 3 for a in game["acts"]):
            raise SystemExit(f"{game['name']} 경로가 너무 짧아요 (단계 {steps}, 퀘스트 {placed}). 문서 모양이 바뀌었는지 확인하세요.")
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"저장: {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
