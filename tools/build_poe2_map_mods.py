"""PoE 2 지도 정규식(/maps의 PoE 2 경로석·서판)의 옵션 목록 PoETools.Web/wwwroot/data/poe2-map-mods.json을 만듭니다.

출처: poe2db (https://poe2db.tw, 데이터는 Grinding Gear Games)의 게임 파일 문구. 같은 문서의 영어판(/us/)과
한국어판(/kr/)을 같은 순서로 짝지어, 게임 화면에 보이는 영어·한글 줄을 얻습니다.
- 경로석: Waystones 문서의 "Waystones Mods"·"Desecrated Waystone Mods" 표
  (옵션 하나에 여러 줄이 있으면, 거래소 옵션에 있는 줄만 화면에 보이는 줄로 씁니다. 나머지 덤 줄
  "#% more Waystones found in Area" 등은 경로석 위쪽 머리 줄(Waystone Drop Chance: +75% 등)로 합쳐 보입니다.)
- 서판: 서판 종류마다 문서(Breach_Tablet 등)의 옵션 데이터(ModsView)와 고정 옵션(종류 줄 + "10 uses remaining")
- 거래소 옵션 문구는 Exiled Exchange 2(MIT)의 en/stats.ndjson으로 확인합니다.
- 머리 줄 이름은 Exiled Exchange 2의 client_strings.js(en/ko)에 있는 것과 같습니다.

결과 파일은 저장소에 넣어 둡니다. 배포 때 다시 만들지 않으니, 패치가 나오면 직접 다시 실행하세요.
사용법: python tools/build_poe2_map_mods.py
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "PoETools.Web" / "wwwroot" / "data" / "poe2-map-mods.json"
USER_AGENT = "PoE-Tools fan site (https://github.com/gomdolit-jeong/PoE-Tools)"
POE2DB = "https://poe2db.tw/{lang}/{page}"
EE2_STATS = "https://raw.githubusercontent.com/Kvan7/Exiled-Exchange-2/master/renderer/public/data/en/stats.ndjson"

# 서판 문서 이름, 화면에 보일 한글 이름 (poe2db 한국어판 기본 아이템 이름과 같음)
TABLETS = [
    ("Breach_Tablet", "tower_augment_breach"),
    ("Delirium_Tablet", "tower_augment_delirium"),
    ("Expedition_Tablet", "tower_augment_expedition"),
    ("Ritual_Tablet", "tower_augment_ritual"),
    ("Abyss_Tablet", "tower_augment_abyss"),
    ("Temple_Tablet", "tower_augment_incursion"),
    ("Overseer_Tablet", "tower_augment_map_boss"),
    ("Irradiated_Tablet", "tower_augment_generic"),
]

# 경로석 머리 줄(콜론 앞 글자). Exiled Exchange 2 client_strings.js의 WAYSTONE_* 값.
WAYSTONE_HEADERS = [
    ("rarity", "아이템 희귀도", "Item Rarity", "아이템 희귀도"),
    ("drop", "경로석 출현 확률", "Waystone Drop Chance", "경로석 출현 확률"),
    ("pack", "무리 규모", "Pack Size", "무리 규모"),
    ("magic", "마법 몬스터", "Magic Monsters", "마법 몬스터"),
    ("rare", "희귀 몬스터", "Rare Monsters", "희귀 몬스터"),
    ("monster_rarity", "몬스터 희귀도", "Monster Rarity", "몬스터 희귀도"),
    ("effectiveness", "몬스터 효율", "Monster Effectiveness", "몬스터 효율"),
]
# 머리 줄이 아닌 경로석 위쪽 줄(정규식 글자가 여기에 걸리면 안 됨)
WAYSTONE_OTHER_LINES = [("Monster Level", "몬스터 레벨"), ("Revives Available", "부활 횟수"), ("Waystone Tier", "경로석 등급"),
                        ("Item Level", "아이템 레벨"), ("Rarity", "아이템 희귀도"), ("Corrupted", "타락")]


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        text = response.read().decode("utf-8")
    time.sleep(1)  # poe2db에 부담을 주지 않게 천천히 받습니다.
    return text


def clean(fragment: str) -> list[str]:
    """옵션 HTML → 줄 목록. 숫자와 범위는 "#"로 바꿉니다(게임 화면의 숫자 자리)."""
    fragment = re.sub(r"<br\s*/?>", "\n", fragment)
    text = html.unescape(re.sub(r"<[^>]+>", "", fragment))
    text = re.sub(r"\(\s*[+-]?\d+(?:\.\d+)?\s*[—–-]\s*[+-]?\d+(?:\.\d+)?\s*\)", "#", text)
    text = re.sub(r"[+-]?\d+(?:\.\d+)?", "#", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # 번역이 없는 내부 이름 줄("expedition elite pack size +% [#]")은 게임에 보이지 않으므로 뺍니다.
    return [line for line in lines if line and not re.fullmatch(r"[a-z0-9 _+%#\-]+\[#\]", line)]


def key(line: str) -> str:
    """영어 줄을 거래소 문구와 맞대기 위한 모양(부호 없앰)."""
    line = re.sub(r"[+-]?\d+(?:\.\d+)?", "#", line)  # 거래소 문구에 박힌 숫자("3 out of every 10")도 자리로 봅니다.
    return re.sub(r"[+-]#", "#", line).strip().lower()


EE2_KO_STATS = EE2_STATS.replace("/en/", "/ko/")


VARIANTS: dict[str, tuple[list[str], list[str]]] = {}


def placeholders(text: str) -> str:
    """거래소 문구의 숫자 자리 모양을 poe2db 줄과 같게 합니다("+#%" → "#%", 박힌 숫자 → "#")."""
    return re.sub(r"[+-]?(?:#|\d+(?:\.\d+)?)", "#", text).strip()


def stats(url: str) -> list[dict]:
    """EE2 옵션 데이터(한 줄에 JSON 하나). 1.0부터 글자가 같은 옵션 여러 개를 {"resolve", "stats": [...]} 한 줄로 묶은 것은 풉니다."""
    rows = [json.loads(raw) for raw in fetch(url).splitlines() if raw.strip()]
    return [stat for row in rows for stat in (row["stats"] if "stats" in row else [row])]


def trade_text() -> dict[str, set[str]]:
    """거래소 영어 문구(key) → 같은 옵션의 한국어 문구(key)들. 한국어 줄 순서가 영어와 다를 때 짝을 찾는 데 씁니다.
    같은 옵션의 다른 모양(값이 1일 때의 단수형 등, 반대 뜻 "reduced"는 뺌)은 VARIANTS에 모읍니다."""
    korean: dict[str, list[dict]] = {}
    for stat in stats(EE2_KO_STATS):
        korean.setdefault(stat["ref"], stat["matchers"])
    result: dict[str, set[str]] = {}
    for stat in stats(EE2_STATS):
        ko_matchers = korean.get(stat["ref"], [])
        same = [m for m in stat["matchers"] if not m.get("negate")]
        same_ko = [m for m in ko_matchers if not m.get("negate")]
        variants = ([placeholders(m["string"]) for m in same], [placeholders(m["string"]) for m in same_ko])
        for matcher in stat["matchers"]:
            result.setdefault(key(matcher["string"]), set()).update(key(m["string"]) for m in ko_matchers)
            if not matcher.get("negate"):
                VARIANTS.setdefault(key(matcher["string"]), variants)
    return result


def with_variants(entry: dict) -> dict:
    """옵션에 거래소 문구의 다른 모양을 붙입니다(정규식이 모든 모양에 걸려야 함). 여러 줄 옵션은 그대로 둡니다."""
    if "\n" in entry["en"]:
        return entry
    en, ko = VARIANTS.get(key(entry["en"]), ([], []))
    # 같은 문장의 단수·복수 모양만 남깁니다("Map contains an additional Shrine" ↔ "Map contains # additional Shrines").
    # 같은 거래소 옵션에 묶인 다른 아이템용 문구("Your Maps contain …", "Area contains …")는 서판·경로석에 나오지 않습니다.
    def plural_en(t: str) -> str:
        return re.sub(r"[se]", "", re.sub(r"\ban?\b", "#", t.lower()))

    def plural_ko(t: str) -> str:
        return re.sub(r"#\S*\s?", "", t).strip()

    also_en = [t for t in dict.fromkeys(en) if t and "\n" not in t and key(t) != key(entry["en"])
               and plural_en(t) == plural_en(entry["en"])]
    also_ko = [t for t in dict.fromkeys(ko) if t and "\n" not in t and entry["ko"] and key(t) != key(entry["ko"])
               and plural_ko(t) == plural_ko(entry["ko"])]
    if also_en:
        entry["alsoEn"] = also_en
    if also_ko:
        entry["alsoKo"] = also_ko
    return entry


def tables(page: str) -> dict[str, list[list[str]]]:
    """문서의 옵션 표: 표 제목(영어판 기준 순서) → 행마다 설명 칸."""
    result = []
    for m in re.finditer(r'<tbody id="[^"]+">', page):
        body = page[m.end():page.index("</tbody>", m.end())]
        rows = [re.findall(r"<td>(.*?)</td>", row, re.S) for row in body.split("<tr>")[1:]]
        result.append([r[-1] if r else "" for r in rows])
    return result


def table_titles(page: str) -> list[str]:
    titles = []
    for m in re.finditer(r'<tbody id="[^"]+">', page):
        heads = re.findall(r'class="[^"]*card-header[^"]*"[^>]*>(.*?)</', page[max(0, m.start() - 3000):m.start()])
        titles.append(re.sub(r"<[^>]+>", "", heads[-1]).strip() if heads else "")
    return titles


def modsview(page: str) -> dict:
    start = page.index("new ModsView(") + len("new ModsView(")
    return json.loads(page[start:page.index(");\n});", start)])


def add(mods: dict, en: str, ko: str | None, group: str) -> None:
    entry = mods.setdefault(en, {"en": en, "ko": ko, "group": group})
    if not entry["ko"] and ko:
        entry["ko"] = ko


# 경로석 옵션의 덤 줄: 화면에는 안 보이고 위쪽 머리 줄(Waystone Drop Chance, Rare Monsters 등)로 합쳐집니다.
BONUS = ["waystones found in area", "more effectiveness", "rarity of items found in this area", "more pack size",
         "magic and rare monsters", "more chance of monster modifiers", "#% increased rare monsters",
         "#% increased magic monsters"]


def korean_for(en: str, en_lines: list[str], ko_lines: list[str], trade: dict[str, set[str]]) -> str | None:
    """영어 줄(두 줄이면 줄바꿈으로 이은 것)에 맞는 한국어 줄. 거래소 한국어 문구로 찾고, 없으면 같은 자리의 줄."""
    wanted = trade.get(key(en), set())
    candidates = ko_lines + [a + "\n" + b for a, b in zip(ko_lines, ko_lines[1:])]
    for ko in candidates:
        if key(ko) in wanted:
            return ko
    if len(en_lines) == len(ko_lines) and "\n" not in en:
        return ko_lines[en_lines.index(en)]
    return None


def visible(en_lines: list[str], trade: dict[str, set[str]]):
    """옵션 한 행에서 화면에 보이는 영어 줄(거래소 옵션에 있는 줄). 두 줄짜리 옵션은 이어서 확인합니다."""
    i = 0
    while i < len(en_lines):
        if i + 1 < len(en_lines) and key(en_lines[i] + "\n" + en_lines[i + 1]) in trade:
            yield en_lines[i] + "\n" + en_lines[i + 1]
            i += 2
            continue
        line = en_lines[i]
        bonus = len(en_lines) > 1 and any(b in key(line) for b in BONUS)
        if key(line) in trade and not bonus:
            yield line
        i += 1


def waystones(trade: dict[str, set[str]], report: list[str]) -> dict:
    us, kr = fetch(POE2DB.format(lang="us", page="Waystones")), fetch(POE2DB.format(lang="kr", page="Waystones"))
    titles, us_tables, kr_tables = table_titles(us), tables(us), tables(kr)
    if len(us_tables) != len(kr_tables):
        sys.exit("경로석 문서의 영어·한국어 표 수가 다릅니다")
    mods: dict[str, dict] = {}
    hidden: set[str] = set()
    for title, us_rows, kr_rows in zip(titles, us_tables, kr_tables):
        group = "모독" if title.startswith("Desecrated") else "일반" if "Waystones Mods" in title else None
        if group is None:
            continue
        for us_cell, kr_cell in zip(us_rows, kr_rows):
            en_lines, ko_lines = clean(us_cell), clean(kr_cell)
            shown = list(visible(en_lines, trade))
            for en in shown:
                ko = korean_for(en, en_lines, ko_lines, trade)
                if ko is None:
                    report.append(f"한국어 줄을 찾지 못함: {en!r} / {ko_lines}")
                add(mods, en, ko, group)
            hidden.update(l for l in en_lines if not any(l in s for s in shown))

    # 경로석 설명 줄(검색창은 아이템의 모든 글자를 찾으므로 정규식 글자가 여기에 걸리면 안 됨)
    others_en = [h[2] for h in WAYSTONE_HEADERS] + [o[0] for o in WAYSTONE_OTHER_LINES]
    others_ko = [h[3] for h in WAYSTONE_HEADERS] + [o[1] for o in WAYSTONE_OTHER_LINES]
    for lang, target in (("us", others_en), ("kr", others_ko)):
        page = fetch(POE2DB.format(lang=lang, page="Waystone_%28Tier_15%29"))
        target += [l for m in re.finditer(r'<div class="(?:default fst-italic|itemName[^"]*)">(.*?)</div>', page, re.S)
                   for l in clean(m.group(1))]
        target += ["Waystone (Tier #)" if lang == "us" else "경로석 (#등급)"]
    report.append("경로석에서 머리 줄로 합쳐지는 줄(목록에서 뺌): " + " / ".join(sorted(hidden)))
    headers = [{"id": i, "label": label, "en": en, "ko": ko} for i, label, en, ko in WAYSTONE_HEADERS]
    return {"headers": headers, "mods": [with_variants(m) for m in mods.values()],
            "othersEn": list(dict.fromkeys(others_en)), "othersKo": list(dict.fromkeys(others_ko))}


def tablets(trade: dict[str, set[str]], report: list[str]) -> dict:
    mods: dict[str, dict] = {}
    types = []
    others_en, others_ko = [], []
    group_name = {}
    for page_name, tag in TABLETS:
        us, kr = fetch(POE2DB.format(lang="us", page=page_name)), fetch(POE2DB.format(lang="kr", page=page_name))
        # 기본 아이템 이름과 고정 옵션(종류 줄 + 사용 횟수)
        name_en = html.unescape(re.search(r'"Code":"([^"]+)"', us).group(1))
        link = modsview(kr)["baseitem"].get("link_name") or ""
        name_ko = html.unescape(re.sub(r"<[^>]+>", "", link.split("<span")[0])).strip()
        implicit_en = clean(re.search(r'<div class="implicitMod">(.*?)</div>', us, re.S).group(1))
        implicit_ko = clean(re.search(r'<div class="implicitMod">(.*?)</div>', kr, re.S).group(1))
        label = re.sub(r"\s*서판$", "", name_ko).strip() or name_en
        group_name[tag] = label
        types.append({"id": tag, "label": label, "en": implicit_en[0], "ko": implicit_ko[0]})
        others_en += [name_en, *implicit_en[1:]]
        others_ko += [name_ko, *implicit_ko[1:]]
        for lang, target in (("us", others_en), ("kr", others_ko)):
            page = us if lang == "us" else kr
            target += [l for m in re.finditer(r'<div class="default fst-italic">(.*?)</div>', page, re.S)
                       for l in clean(m.group(1))]

        us_mods, kr_mods = modsview(us)["normal"], modsview(kr)["normal"]
        if len(us_mods) != len(kr_mods):
            sys.exit(f"{page_name}: 영어·한국어 옵션 수가 다릅니다")
        for u, k in zip(us_mods, kr_mods):
            en_lines, ko_lines = clean(u["str"]), clean(k["str"])
            if len(en_lines) != len(ko_lines):
                report.append(f"줄 수가 달라 건너뜀: {en_lines} / {ko_lines}")
                continue
            spawn = [t for t in u.get("spawn_no", []) if t != "default"]
            group = "공통" if not spawn else spawn[0]
            text_en, text_ko = "\n".join(en_lines), "\n".join(ko_lines)
            add(mods, text_en, text_ko, group)

    for entry in mods.values():
        entry["group"] = group_name.get(entry["group"], entry["group"])
    type_lines = [t["en"] for t in types]
    return {"types": types, "mods": [with_variants(m) for m in mods.values() if m["en"] not in type_lines],
            "othersEn": list(dict.fromkeys(others_en + type_lines)),
            "othersKo": list(dict.fromkeys(others_ko + [t["ko"] for t in types]))}


def main() -> None:
    report: list[str] = []
    trade = trade_text()
    result = {"waystone": waystones(trade, report), "tablet": tablets(trade, report)}
    missing = [m["en"] for kind in ("waystone", "tablet") for m in result[kind]["mods"] if not m["ko"]]
    if len(result["waystone"]["mods"]) < 30 or len(result["tablet"]["mods"]) < 30:
        sys.exit("옵션이 너무 적습니다: poe2db 문서 모양이 바뀌었는지 확인하세요")
    OUT.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(f"{OUT.name}: 경로석 옵션 {len(result['waystone']['mods'])}개, 서판 종류 {len(result['tablet']['types'])}개, "
          f"서판 옵션 {len(result['tablet']['mods'])}개, 한글 없음 {len(missing)}개")
    for line in report:
        print(" -", line)


if __name__ == "__main__":
    main()
