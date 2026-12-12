"""PoE 2용 PoB 한글 툴팁 데이터를 모아 tools/poe2/ 에 저장합니다.

PoE 1용(crawl_korean_stats.py, crawl_korean_tree.py)과 같은 형식으로 만들어서 tools/pob/korean_tooltips.py가 그대로 씁니다.
- tools/poe2/korean_stats.json: [영어 틀, 한글 틀, 자리 목록] 목록 (아이템 옵션 줄 번역)
- tools/poe2/korean_items.json: 기본·고유 아이템과 젬의 영어 이름 → 한글 이름
- tools/poe2/korean_tree.json: 패시브 트리 노드 번호 → 한글 이름·설명

출처
- 옵션·아이템·젬: Exiled Exchange 2 (https://github.com/Kvan7/Exiled-Exchange-2, MIT, 데이터는 Grinding Gear Games)의
  언어별 데이터(renderer/public/data/{en,ko}/stats.ndjson·items.ndjson). RePoE의 PoE 2 판에는 한국어가 없어서 이걸 씁니다.
  - stats: 같은 영어 원문(ref)의 영어·한국어 matchers가 같은 순서로 짝지어져 있습니다. 숫자 자리는 모두 "#"이고
    부호(+)는 빠져 있어서, 자리 목록의 세 번째 값을 2(PoB 줄의 부호를 그대로 씀)로 둡니다.
  - 숫자 자리 번호가 없어서 한국어의 n번째 "#"에 영어의 n번째 "#" 값을 넣습니다 (어순이 바뀌는 문장은 드묾).
- EE2에 없는 스킬(무기·전직·고유 아이템이 주는 것)·새 고유 아이템 이름: poe2db us·kr 목록 문서(스킬 젬·보조 젬·정신 젬·고유 아이템)를
  같은 주소끼리 짝지어 채웁니다.
- 패시브 트리: poe2db(https://poe2db.tw/kr/passive-skill-tree)가 읽는 게임 트리 데이터 한국어판. 노드 번호는 PoB와 같습니다.

결과 파일은 저장소에 넣어 두고, 배포할 때 GitHub Actions가 다시 받습니다 (실패하거나 너무 적으면 저장소 파일을 씀).
사용법: python tools/crawl_poe2_korean.py
"""

from __future__ import annotations

import html
import json
import re
import urllib.request
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "poe2"
USER_AGENT = "PoE-Tools fan site (https://github.com/gomdolit-jeong/PoE-Tools)"
EE2 = "https://raw.githubusercontent.com/Kvan7/Exiled-Exchange-2/master/renderer/public/data/"
# poe2db 트리 버전. tools/pob/build.sh의 PoE 2 KEEP_TREES 중 최신(1_0)과 맞춥니다.
TREE_VERSION = "1.0"
TREE_URL = f"https://poe2db.tw/data/passive-skill-tree/{TREE_VERSION}/data_kr.json"

# crawl_korean_stats.py·KoreanMods.lua와 같은 숫자 규칙: 부호가 붙을 수 있는 정수·소수
NUMBER = re.compile(r"[+-]?\d+\.?\d*")
KEEP_SIGN = 2  # KoreanMods.lua: PoB 줄의 숫자를 부호까지 그대로 넣습니다.


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def ndjson(lang: str, name: str) -> list[dict]:
    text = fetch(f"{EE2}{lang}/{name}.ndjson").decode("utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def english_key(text: str) -> tuple[str, list[int]] | None:
    """영어 문장 → (PoB 줄과 같은 틀, "#" 자리마다 틀 안에서 몇 번째 숫자인지). 박힌 숫자도 "#"가 됩니다."""
    parts, slots, index = [], [], 0
    for token in re.split(r"([+-]?#|[+-]?\d+\.?\d*)", text):
        if not token:
            continue
        if token.lstrip("+-") == "#":
            slots.append(index)
            parts.append("#")
            index += 1
        elif NUMBER.fullmatch(token):
            parts.append("#")
            index += 1
        else:
            parts.append(token)
    key = "".join(parts).strip()
    return (key, slots) if re.search(r"[A-Za-z]", key) else None


def korean_template(text: str, slots: list[int]) -> tuple[str, list[list[int]]] | None:
    """한국어 문장의 n번째 "#"를 {n}으로 바꾸고 자리 목록을 만듭니다. "#" 개수가 다르면 None."""
    pieces = re.split(r"[+-]?#", text.strip())
    if len(pieces) - 1 != len(slots) or not text.strip() or text.strip() == "-":
        return None
    template = pieces[0]
    for n, piece in enumerate(pieces[1:]):
        template += f"{{{n}}}" + piece
    return template, [[n, position, KEEP_SIGN] for n, position in enumerate(slots)]


def stat_entries(lang: str) -> list[dict]:
    """stats.ndjson 줄 목록. 같은 문장이 아이템마다 다르게 풀리는 줄은 {"resolve": …, "stats": [...]}로 묶여 있어서 풀어 씁니다."""
    entries = []
    for entry in ndjson(lang, "stats"):
        entries.extend(entry["stats"] if "ref" not in entry and isinstance(entry.get("stats"), list) else [entry])
    return [entry for entry in entries if "ref" in entry]


def stat_rows() -> tuple[list[list], int]:
    english = {e["ref"]: e for e in stat_entries("en")}
    table: dict[str, list] = {}
    skipped = 0
    for ko_entry in stat_entries("ko"):
        en_entry = english.get(ko_entry["ref"])
        en_matchers = (en_entry or {}).get("matchers", [])
        ko_matchers = ko_entry.get("matchers", [])
        if len(en_matchers) != len(ko_matchers):
            skipped += 1
            continue
        pairs = list(zip(en_matchers, ko_matchers))
        # "Allocates #"·"# to Level of all # Skills"처럼 이름이 여러 개 딸린 줄은 언어마다 순서가 달라서
        # 순서가 아니라 항목 번호(value)로 짝짓습니다.
        if all("value" in m for m in en_matchers + ko_matchers):
            korean_by_value = {m["value"]: m for m in ko_matchers}
            pairs = [(en, korean_by_value[en["value"]]) for en in en_matchers if en["value"] in korean_by_value]
        for en, ko in pairs:
            if "\n" in en["string"] or "\n" in ko["string"] or en.get("negate") != ko.get("negate"):
                skipped += 1
                continue
            parsed = english_key(en["string"])
            translated = parsed and korean_template(ko["string"], parsed[1])
            # 번역이 안 된(영어 그대로인) 문장은 덧붙일 필요가 없습니다.
            if not translated or not re.search(r"[가-힣]", translated[0]):
                skipped += 1
                continue
            key = parsed[0]
            # 같은 영어 틀이 여러 번 나오면 처음 것을 씁니다.
            table.setdefault(key, [key, translated[0], translated[1]])
    return sorted(table.values()), skipped


def item_names() -> dict[str, str]:
    """기본·고유 아이템과 젬: 영어 이름 → 한글 이름 (PoB 보조 젬 이름은 끝의 " Support"가 없을 수 있음)"""
    names: dict[str, str] = {}
    for item in ndjson("ko", "items"):
        en_name, ko_name = item.get("refName"), item.get("name")
        if en_name and ko_name and en_name != ko_name and re.search(r"[가-힣]", ko_name):
            names.setdefault(en_name, ko_name)
            if item.get("namespace") == "GEM" and en_name.endswith(" Support"):
                names.setdefault(en_name[: -len(" Support")], ko_name)
    # 아이템이 주는 스킬("Grants Skill: Level # Purity of Fire")의 이름 — 계산 탭 자세히 보기의 출처 이름에 씁니다.
    granted = {row.get("ref"): row for row in stat_entries("ko")}
    for ref, row in granted.items():
        en_match = re.fullmatch(r"Grants Skill: Level # (.+)", ref or "")
        ko_match = en_match and re.fullmatch(r"스킬 부여: #레벨 (.+)", (row.get("matchers") or [{}])[0].get("string", ""))
        if ko_match:
            names.setdefault(en_match.group(1), ko_match.group(1))
    return names


# poe2db 목록 문서: 같은 주소(영어 이름 기반)를 us·kr 판에서 짝지어 EE2에 없는 이름을 채웁니다.
# 무기·전직·고유 아이템이 주는 스킬과 새 시즌 고유 아이템은 EE2 items에 늦게 들어오거나 아예 없습니다.
POE2DB_LISTS = ("Skill_Gems", "Support_Gems", "Spirit_Gems", "Unique_item")
POE2DB_LINK = re.compile(r'<a class="(?:gemitem|UniqueItem)"[^>]*href="/(?:us|kr)/([^"#?]+)">(.*?)</a>', re.S)


def poe2db_list(lang: str, page: str) -> dict[str, str]:
    """poe2db 목록 문서 → {주소: 표시 이름}. 고유 아이템은 기본 아이템 이름을 빼고 고유 이름만 씁니다."""
    names: dict[str, str] = {}
    for slug, inner in POE2DB_LINK.findall(fetch(f"https://poe2db.tw/{lang}/{page}").decode("utf-8")):
        unique = re.search(r'<span class="uniqueName">(.*?)</span>', inner, re.S)
        text = html.unescape(re.sub(r"<[^<>]*>", "", unique.group(1) if unique else inner)).strip()
        if text:  # 그림만 있는 링크는 건너뜁니다.
            names.setdefault(slug, text)
    return names


def poe2db_names() -> dict[str, str]:
    names: dict[str, str] = {}
    for page in POE2DB_LISTS:
        english, korean = poe2db_list("us", page), poe2db_list("kr", page)
        for slug, en_name in english.items():
            ko_name = korean.get(slug)
            if ko_name and ko_name != en_name and re.search(r"[가-힣]", ko_name):
                names.setdefault(en_name, ko_name)
                if en_name.endswith(" Support"):
                    names.setdefault(en_name[: -len(" Support")], ko_name)
    return names


def clean(line: str) -> str:
    """poe2db 설명 줄의 표시를 걷어 냅니다: "[코드|한글]" → 한글, "<underline>{글자}" → 글자"""
    line = re.sub(r"\[[^\[\]|]*\|([^\[\]]*)\]", r"\1", line)
    line = re.sub(r"\[([^\[\]|]*)\]", r"\1", line)
    line = re.sub(r"<[^<>{}]*>\{([^{}]*)\}", r"\1", line)
    return re.sub(r"<[^<>]*>", "", line).strip()


def tree_nodes() -> dict[str, dict]:
    data = json.loads(fetch(TREE_URL).decode("utf-8"))
    nodes = {}
    for node_id, node in data.get("nodes", {}).items():
        name = clean(node.get("name") or "")
        if node_id.isdigit() and name:
            nodes[node_id] = {"name": name, "stats": [clean(s) for s in node.get("stats", []) if clean(s)]}
    return nodes


def save(name: str, data, minimum: int, count: int, label: str) -> None:
    # 출처 모양이 바뀌어 거의 못 읽었으면 기존 파일을 그대로 둡니다 (배포 때 자동 실행).
    if count < minimum:
        print(f"경고: {label}이(가) 너무 적어 기존 {name}을(를) 둡니다: {count}개 (최소 {minimum})")
        return
    path = OUT_DIR / name
    if isinstance(data, dict):
        text = json.dumps(data, ensure_ascii=False, indent=0, sort_keys=True)
    else:
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("],[", "],\n[")
    path.write_text(text, encoding="utf-8")
    print(f"{path}: {label} {count}개, {path.stat().st_size // 1024}KB")


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    failed = []
    for label, job in (("옵션 문장", "stats"), ("아이템 이름", "items"), ("트리 노드", "tree")):
        try:
            if job == "stats":
                rows, skipped = stat_rows()
                print(f"옵션 문장 건너뜀 {skipped}개")
                save("korean_stats.json", rows, 1500, len(rows), label)
            elif job == "items":
                names = item_names()
                try:
                    extra = {k: v for k, v in poe2db_names().items() if k not in names}
                    names.update(extra)
                    print(f"poe2db에서 채운 스킬·고유 아이템 이름 {len(extra)}개")
                except Exception as error:  # poe2db가 안 되면 EE2 이름만 씁니다.
                    print(f"경고: poe2db 스킬·고유 아이템 이름을 받지 못했습니다: {error}")
                # 출처에서 빠진 옛 이름(게임에서 없어진 보조 젬 단계·고유 아이템 등)도 PoB에는 남아 있어서 기존 번역을 둡니다.
                old_path = OUT_DIR / "korean_items.json"
                if old_path.exists():
                    kept = {k: v for k, v in json.loads(old_path.read_text(encoding="utf-8")).items() if k not in names}
                    names.update(kept)
                    print(f"출처에 없어 기존 번역을 둔 이름 {len(kept)}개")
                save("korean_items.json", dict(sorted(names.items())), 2000, len(names), label)
            else:
                nodes = tree_nodes()
                save("korean_tree.json", {"version": TREE_VERSION, "nodes": nodes}, 2000, len(nodes), label)
        except Exception as error:  # 하나가 실패해도 나머지는 받습니다.
            print(f"경고: {label}을(를) 받지 못해 기존 파일을 둡니다: {error}")
            failed.append(label)
    if failed:
        raise SystemExit(f"받지 못한 것: {', '.join(failed)}")


if __name__ == "__main__":
    main()
