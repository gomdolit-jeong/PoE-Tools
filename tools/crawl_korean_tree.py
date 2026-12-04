"""PoB 패시브 툴팁에 쓸 패시브 트리 전체 노드의 한글 이름·설명을 poedb(https://poedb.tw/kr/passive-skill-tree/)에서 받아
korean_tree.json으로 저장합니다.

- poedb 패시브 트리 화면이 읽는 게임 트리 데이터(한국어판)를 그대로 씁니다. 노드 번호는 게임·PoB와 같습니다.
- timeless_korean.json의 "tree"는 주요·핵심 패시브만 있어서, 작은 패시브(예: Life and Armour)와 전직 노드는
  이 파일로 채웁니다 (tools/pob/korean_tooltips.py가 PoB 트리 파일의 노드 번호로 영어 이름과 맞춥니다).
- 설명 줄의 "[스킬코드|한글]" 표시는 한글 부분만 남깁니다.

결과 파일은 저장소에 넣어 두고, 배포할 때 GitHub Actions가 다시 받습니다 (실패하거나 너무 적으면 저장소 파일을 씀).
사용법: python tools/crawl_korean_tree.py
"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "korean_tree.json"
USER_AGENT = "PoE-Tools fan site (https://github.com/gomdolit-jeong/PoE-Tools)"
# poedb 패시브 트리 스크립트(passive-skill-tree-canvas.js)가 쓰는 주소: /data/passive-skill-tree/{버전}/data_kr.json
VERSION = "3.30"
URL = f"https://poedb.tw/data/passive-skill-tree/{VERSION}/data_kr.json"
MINIMUM = 2000


def clean(line: str) -> str:
    return re.sub(r"\[[^\[\]|]*\|([^\[\]]*)\]", r"\1", line).strip()


def main() -> None:
    request = urllib.request.Request(URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8"))
    nodes = {}
    for node_id, node in data.get("nodes", {}).items():
        name = (node.get("name") or "").strip()
        if not node_id.isdigit() or not name:
            continue
        nodes[node_id] = {"name": name, "stats": [clean(s) for s in node.get("stats", []) if clean(s)]}
    if len(nodes) < MINIMUM:
        raise SystemExit(f"poedb에서 읽은 노드가 너무 적어 기존 파일을 둡니다: {len(nodes)}개 (최소 {MINIMUM})")
    OUT.write_text(json.dumps({"version": VERSION, "nodes": nodes}, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    print(f"{OUT}: 노드 {len(nodes)}개")


if __name__ == "__main__":
    main()
