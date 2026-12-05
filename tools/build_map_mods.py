"""지도 정규식 페이지(/maps)의 옵션 목록 PoETools.Web/wwwroot/data/map-mods.json을 만듭니다.

PoE 거래소 앱(PoE_TradeSearch)의 지도 탐색기와 같은 규칙(MapModCatalog.Build)으로 만듭니다.
- 입력: 거래소 옵션 데이터 두 개(영문 서버, 카카오 서버의 /api/trade/data/stats 응답 JSON)와
  tools/map_explorer.json(머리 줄, 자주 쓰는 옵션, 자동으로 더할 옵션의 시작 말·제외 말)
- 영문 문구를 영문 데이터에서 찾아 id를 얻고, 같은 id의 한글 문구를 카카오 데이터에서 가져옵니다.
- 목록에 없는 지도 옵션 글자와 머리 줄 이름도 "others"에 모아, 정규식이 다른 줄에 걸리지 않게 합니다.

공식 사이트의 /api/ 경로는 robots.txt에서 자동 수집을 금지하므로 이 스크립트는 직접 받지 않습니다.
거래소 앱이 받아 둔 파일(%LOCALAPPDATA%/PoETradeSearch/stats-global.json, stats-kakao.json)을 읽고,
결과 파일은 저장소에 넣어 둡니다(배포 때 다시 만들지 않음). 리그가 바뀌면 직접 다시 실행하세요.

사용법: python tools/build_map_mods.py [영문 stats.json] [카카오 stats.json]
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "map_explorer.json"
OUT = ROOT.parent / "PoETools.Web" / "wwwroot" / "data" / "map-mods.json"
CACHE = Path(os.environ.get("LOCALAPPDATA", "")) / "PoETradeSearch"

# 지도 옵션으로 보이는 영문 문구의 시작. 목록 밖 옵션과 겹치지 않는 글자를 고를 때만 쓰므로 넉넉하게 잡는다.
MAP_LIKE_STARTS = ["Monster", "Player", "Area ", "Rare Monsters", "Unique ", "Map ", "Magic Monsters",
                   "Buffs on Players", "+#% Monster"]


def load_stats(path: Path) -> list[dict]:
    """거래소 stats 응답 → [{id, text, type}] (type이 없으면 묶음 id)"""
    data = json.loads(path.read_text(encoding="utf-8"))
    return [{"id": e["id"], "text": e["text"], "type": e.get("type") or g["id"]}
            for g in data["result"] for e in g["entries"]]


def build(config: dict, english: list[dict], korean: list[dict]) -> dict:
    explicit = [s for s in english if s["type"] == "explicit"]
    ids_by_english: dict[str, list[str]] = {}
    for s in explicit:
        ids = ids_by_english.setdefault(s["text"], [])
        if s["id"] not in ids:
            ids.append(s["id"])
    korean_by_id: dict[str, str] = {}
    for s in korean:
        if s["type"] == "explicit":
            korean_by_id.setdefault(s["id"], s["text"])

    starts = config.get("autoStarts") or []
    exclude = config.get("autoExclude") or []
    auto = [s["text"] for s in explicit
            if "\n" not in s["text"] and any(s["text"].startswith(p) for p in starts)
            and not any(x in s["text"] for x in exclude)] if starts else []

    # 자주 쓰는 옵션 먼저, 그다음 자동으로 모은 나머지 지도 옵션(한 줄짜리만).
    mods, seen = [], set()
    for text in list(config.get("mods") or []) + auto:
        if text in seen:
            continue
        seen.add(text)
        ids = ids_by_english.get(text)
        if not ids:  # 거래소 데이터에 없는 문구(시즌에 바뀐 옵션)
            continue
        ko = next((korean_by_id[i] for i in ids if i in korean_by_id), None)
        mods.append({"en": text, "ko": ko})

    chosen = {i for m in mods for i in ids_by_english[m["en"]]}
    others_en, others_ko = [], []
    for s in explicit:
        if s["id"] in chosen or not any(s["text"].startswith(p) for p in MAP_LIKE_STARTS):
            continue
        others_en.append(s["text"])
        if s["id"] in korean_by_id:
            others_ko.append(korean_by_id[s["id"]])
    for h in config.get("headers") or []:
        if h.get("en"):
            others_en.append(h["en"])
        if h.get("ko"):
            others_ko.append(h["ko"])

    def distinct(items):
        return list(dict.fromkeys(items))

    headers = [{k: h[k] for k in ("id", "label", "en", "ko", "hint") if h.get(k)} for h in config.get("headers") or []]
    return {"headers": headers, "mods": mods, "othersEn": distinct(others_en), "othersKo": distinct(others_ko)}


def main() -> None:
    english_path = Path(sys.argv[1]) if len(sys.argv) > 1 else CACHE / "stats-global.json"
    korean_path = Path(sys.argv[2]) if len(sys.argv) > 2 else CACHE / "stats-kakao.json"
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    result = build(config, load_stats(english_path), load_stats(korean_path))
    if len(result["mods"]) < 50:
        sys.exit(f"옵션이 너무 적습니다({len(result['mods'])}개): 입력 파일을 확인하세요")
    OUT.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    missing = sum(1 for m in result["mods"] if not m["ko"])
    print(f"{OUT.name}: 옵션 {len(result['mods'])}개(한글 없음 {missing}개), "
          f"다른 줄 영문 {len(result['othersEn'])}개 / 한글 {len(result['othersKo'])}개")


if __name__ == "__main__":
    main()
