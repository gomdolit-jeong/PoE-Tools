"""PoE 2 군단 주얼 미리보기 페이지(/timeless2)용 트리·변환 후보 데이터를 만듭니다.

사용법: python tools/build_timeless2_tree.py <PoB-PoE2 폴더>/src [결과 파일]
  기본 결과: PoETools.Web/wwwroot/data/timeless2-tree.json

입력 (PathOfBuilding-PoE2, tools/pob/build.sh의 POB2_TAG와 같은 버전을 씁니다)
- src/TreeData/<버전>/tree.json (1_0부터는 tree.lua): 패시브 트리 (GameVersions.lua의 latestTreeVersion)
- src/Data/TimelessJewelData/LegionPassives.lua: 칼구르·심연 핵심/주요 패시브

한글 (없으면 영어만 씀)
- tools/poe2/korean_tree.json: 트리 노드 번호 → 한글 이름·설명 (tools/crawl_poe2_korean.py)
- tools/poe2/korean_legion.json: 군단 패시브 영어 이름 → 한글 이름·설명 (poe2db kr 영웅적인 비극·죽지 않는 증오 문서)

PoE 2는 시드별 변환표가 공개되지 않아서 (PoB-PoE2도 아직 없음) 시드 결과는 만들지 않습니다.
노드 좌표 계산은 PoB-PoE2 PassiveTree.lua와 같습니다 (그룹 좌표 + sin/cos(궤도 각도) × 궤도 반지름).
"""
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_timeless_tree import parse_lua_table  # noqa: E402

POE2 = Path(__file__).resolve().parent / "poe2"
OUT = Path(__file__).resolve().parent.parent / "PoETools.Web" / "wwwroot" / "data" / "timeless2-tree.json"
FACTIONS = ("kalguur", "abyss")


def latest_tree_version(src: Path) -> str:
    text = (src / "GameVersions.lua").read_text(encoding="utf-8")
    versions = re.search(r"treeVersionList\s*=\s*\{([^}]*)\}", text)
    if not versions:
        raise SystemExit("GameVersions.lua에서 treeVersionList를 찾지 못했습니다")
    return re.findall(r'"([^"]+)"', versions.group(1))[-1]


def load_korean(name: str) -> dict:
    path = POE2 / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def key(name: str) -> str:
    """영어 이름 비교용 (poe2db 주소는 작은따옴표를 빼고 공백을 _로 씀)"""
    return re.sub(r"[^a-z0-9]", "", name.lower())


def build_tree(tree: dict, korean: dict):
    constants = tree["constants"]
    radii = constants["orbitRadii"]
    angles = constants["orbitAnglesByOrbit"]
    groups = tree["groups"]  # 목록이고, 그룹 번호는 1부터 (PoB의 Lua 순번)

    nodes = {}
    for node_id, node in tree["nodes"].items():
        # 전직 노드, 그림만 있는 노드(특화 자리), 시작점, 반경이 없는 특수 소켓은 군단 주얼과 상관없어서 뺍니다.
        if (node.get("ascendancyName") or node.get("isOnlyImage") or node.get("classesStart")
                or node.get("isAscendancyStart") or node.get("noRadius") or "group" not in node):
            continue
        group = groups[node["group"] - 1]
        orbit = node["orbit"]
        angle = angles[orbit][node["orbitIndex"]]
        r = radii[orbit]
        x = group["x"] + math.sin(angle) * r
        y = group["y"] - math.cos(angle) * r
        kind = ("S" if node.get("isJewelSocket") else "K" if node.get("isKeystone")
                else "N" if node.get("isNotable") else "n")
        item = {"i": int(node_id), "x": round(x, 1), "y": round(y, 1), "k": kind, "g": node["group"], "o": r}
        if kind in ("K", "N"):
            item["n"] = node["name"]
            item["s"] = node.get("stats") or []
            if ko := korean.get(node_id):
                item["kn"] = ko["name"]
                item["ks"] = ko.get("stats") or []
        if node.get("isAttribute"):
            item["a"] = 1
        nodes[int(node_id)] = (item, node)

    edges = set()
    for nid, (_, node) in nodes.items():
        for c in node.get("connections") or []:
            other = c["id"]
            if other in nodes and other != nid:
                edges.add((min(nid, other), max(nid, other)))

    used_groups = {item["g"] for item, _ in nodes.values()}
    return {
        "groups": {str(g): [round(groups[g - 1]["x"], 1), round(groups[g - 1]["y"], 1)] for g in sorted(used_groups)},
        "nodes": [item for item, _ in sorted(nodes.values(), key=lambda p: p[0]["i"])],
        "sockets": sorted(item["i"] for item, _ in nodes.values() if item["k"] == "S"),
        "edges": sorted([a, b] for a, b in edges),
    }


def build_legion(legion: dict, korean: dict):
    out = {}
    for faction in FACTIONS:
        names = {key(en): ko for en, ko in (korean.get(faction) or {}).items()}

        def entry_of(node):
            entry = {"n": node["dn"], "s": list(node.get("sd") or [])}
            if ko := names.get(key(node["dn"])):
                entry["k"] = ko["name"]
                entry["ks"] = ko["stats"]
            return entry

        keystones, notables = {}, []
        for node in legion["nodes"]:
            nid = node["id"]
            if not nid.startswith(faction + "_"):
                continue
            entry = entry_of(node)
            if m := re.fullmatch(rf"{faction}_keystone_(\d+)", nid):
                keystones[m.group(1)] = entry
            elif "_notable" in nid:
                notables.append(entry)
            elif nid == f"{faction}_small_tribute":
                out.setdefault(faction, {})["small"] = entry
        if not keystones or not notables:
            raise SystemExit(f"LegionPassives.lua에 {faction} 핵심/주요 패시브가 없습니다")
        out.setdefault(faction, {}).update({"keystones": keystones, "notables": sorted(notables, key=lambda e: e["n"])})
    for addition in legion["additions"]:
        if addition["id"] == "abyss_attribute_tribute":
            attribute = {"n": addition["dn"], "s": list(addition.get("sd") or [])}
            # 능력치 노드 공물(+3)은 poe2db에 따로 없어서 작은 패시브 공물(+5) 한글 문장의 숫자만 바꿉니다.
            small = out["abyss"].get("small") or {}
            number = re.search(r"\+\d+", attribute["s"][0]) if attribute["s"] else None
            if small.get("ks") and number:
                attribute["k"] = small["k"]
                attribute["ks"] = [re.sub(r"\+\d+", number.group(0), small["ks"][0])]
            out["abyss"]["attribute"] = attribute
    return out


def load_tree(folder: Path) -> dict:
    """tree.json을 읽습니다. 1_0부터는 tree.lua만 있어서, 없으면 tree.lua를 같은 모양으로 바꿔 읽습니다."""
    if (folder / "tree.json").exists():
        return json.loads((folder / "tree.json").read_text(encoding="utf-8"))
    return like_json(parse_lua_table((folder / "tree.lua").read_text(encoding="utf-8")))


def like_json(value):
    """Lua 표를 tree.json 모양으로: 1..n 번호 표는 목록, 나머지 숫자 키(노드 번호 등)는 글자 키"""
    if isinstance(value, list):
        return [like_json(v) for v in value]
    if not isinstance(value, dict):
        return value
    if value and all(isinstance(k, int) for k in value) and sorted(value) == list(range(1, len(value) + 1)):
        return [like_json(value[k]) for k in range(1, len(value) + 1)]
    return {str(k): like_json(v) for k, v in value.items()}


def main(src: Path, out: Path = OUT):
    version = latest_tree_version(src)
    tree = load_tree(src / "TreeData" / version)
    legion = parse_lua_table((src / "Data" / "TimelessJewelData" / "LegionPassives.lua").read_text(encoding="utf-8"))
    korean_tree = load_korean("korean_tree.json").get("nodes") or {}
    data = {"treeVersion": version, **build_tree(tree, korean_tree),
            "legion": build_legion(legion, load_korean("korean_legion.json"))}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{out}: 트리 {version}, 노드 {len(data['nodes'])}개, 소켓 {len(data['sockets'])}개, "
          f"칼구르 주요 {len(data['legion']['kalguur']['notables'])}개, 심연 주요 {len(data['legion']['abyss']['notables'])}개")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else OUT)
