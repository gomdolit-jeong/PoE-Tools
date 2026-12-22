#!/usr/bin/env bash
# 브라우저에서 돌아가는 Path of Building을 빌드합니다.
# pob-web (https://github.com/atty303/pob-web, MIT)의 드라이버로 PoB Community 원본을 그대로 실행합니다.
#
# 사용법: tools/pob/build.sh <출력 폴더> <사이트 기준 경로, 예: /PoE-Tools/pob/> [게임: poe1(기본) | poe2]
# 필요한 도구(deno, emsdk, cmake, ninja)는 pob-web의 mise.toml 버전을 mise로 설치합니다.
#
# 결과: <출력 폴더>/index.html 과 PoB 데이터(<출력 폴더>/data/games/<게임>/versions/<POB_TAG>/)
set -euo pipefail

# 검증한 버전에 고정합니다. 올릴 때는 PobCode.cs의 트리 버전도 같이 확인합니다.
# PoB를 올릴 때는 pob-web의 version.json에서 그 버전이 "tested"인 커밋을 고릅니다
# (PoB 새 버전이 pob-web의 Lua 실행기 수정을 요구하기도 합니다. 예: v2.68).
# v2.69.x는 pob-web version.json에 "failed"로 되어 있습니다(이유는 확인 못 함, 새 Lua 문법으로 보임).
# 새 문법은 lua_compat.py가 바꾸고, pob-web 커밋은 그 뒤 version.json만 바뀌어서 그대로 둡니다.
POB_WEB_COMMIT="${POB_WEB_COMMIT:-7f25457763b0452bf4f024e9a305442418c26601}"
COI_VERSION="0.1.7"
GAME="${3:-poe1}"
case "$GAME" in
  poe1)
    POB_REPO_URL="https://github.com/PathOfBuildingCommunity/PathOfBuilding.git"
    POB_TAG="${POB_TAG:-v2.69.1}"
    # 이 패시브 트리 버전만 올립니다 (최신 정규 리그 2개 + 최신 프레시아). 나머지는 용량 때문에 뺍니다.
    # PobCode.cs의 TreeVersion·PhreciaTreeVersion이 이 안에 있어야 합니다.
    KEEP_TREES="3_30 3_29 3_28_alternate"
    ;;
  poe2)
    # PoE 2용 PoB (PathOfBuilding-PoE2). pob-web의 version.json에 아직 "tested" 표시가 없는 버전이라
    # 올릴 때는 배포된 pob2/에서 빌드를 열고 계산까지 되는지 직접 확인합니다.
    POB_REPO_URL="https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2.git"
    POB_TAG="${POB2_TAG:-v0.27.0}"
    KEEP_TREES="1_0 0_5"
    ;;
  *)
    echo "알 수 없는 게임입니다: $GAME (poe1 또는 poe2)" >&2
    exit 1
    ;;
esac

OUT="$(realpath -m "$1")"
BASE="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="${POB_WORK:-$HERE/../../.pob-work}"

mkdir -p "$WORK"
cd "$WORK"
if [ ! -d pob-web/.git ]; then
  git init -q pob-web
  git -C pob-web remote add origin https://github.com/atty303/pob-web.git
fi
cd pob-web
git fetch -q --depth 1 origin "$POB_WEB_COMMIT"
git checkout -q --force FETCH_HEAD
git submodule update -q --init --depth 1

mise trust --yes mise.toml
mise install deno emsdk cmake ninja
eval "$(mise env -s bash)"
deno ci

# 1) PoB 실행기(Lua + 그리기)를 WebAssembly로 빌드. 캐시된 빌드는 같은 pob-web 커밋일 때만 다시 씁니다.
DRIVER_MARK=packages/driver/dist/.gacha-commit
if [ ! -f packages/driver/dist/release/driver.wasm ] || [ "$(cat "$DRIVER_MARK" 2>/dev/null)" != "$POB_WEB_COMMIT" ]; then
  deno task repo driver-build
  echo "$POB_WEB_COMMIT" > "$DRIVER_MARK"
fi

# 2) PoB 원본(Lua 코드와 데이터)을 받아서 안 쓰는 트리 버전을 지우고 묶기
POB_REPO="packages/packer/build/$GAME/$POB_TAG/repo"
rm -rf "packages/packer/build/$GAME/$POB_TAG"
git clone -q --depth 1 --branch "$POB_TAG" "$POB_REPO_URL" "$POB_REPO"
# shellcheck disable=SC2086
python3 "$HERE/trim_pob.py" "$POB_REPO" $KEEP_TREES
# 패시브·아이템 툴팁에 한글을 덧붙입니다 (계산용 영어 문장은 그대로). 넣을 자리가 없으면 경고만 합니다.
# PoE 2는 tools/poe2/의 한글 데이터(tools/crawl_poe2_korean.py)를 씁니다. 주요 패시브 이름 표(timeless_korean.json)는
# PoE 2용이 없어서 없는 경로를 주고, 같은 폴더의 korean_tree.json(노드 번호별)만 씁니다.
if [ "$GAME" = poe1 ]; then
  KOREAN_DIR="$HERE/.."
else
  KOREAN_DIR="$HERE/../poe2"
fi
python3 "$HERE/korean_tooltips.py" "$POB_REPO" "$KOREAN_DIR/timeless_korean.json" "$KOREAN_DIR/korean_stats.json" || echo "경고: 한글 툴팁을 넣지 못했습니다 (PoB는 영어로 빌드)"
# PoB 새 버전(PoE2 v0.24.0~, PoE1 v2.69.0~)이 쓰는 확장 문법(continue, a?.b, |x| -> 식)을 pob-web의 Lua가 읽게 일반 Lua로 바꿉니다.
# 바꾸지 못한 파일이 있으면 경고가 나오고, 그 파일을 읽는 순간 PoB가 시작되지 않습니다.
python3 "$HERE/lua_compat.py" "$POB_REPO"
# PoE 2 1.0 트리(TreeData/1_0)는 배경·아이콘을 .webp로 씁니다. 묶음 도구는 png/jpg만 그림으로 올려서 트리 그림이 빠지므로
# .webp도 그림으로 올리게 합니다 (브라우저가 createImageBitmap으로 읽고, 크기는 image-dimensions가 webp도 읽습니다).
sed -i 's#const isImage = extension === ".png" || extension === ".jpg";#const isImage = extension === ".png" || extension === ".jpg" || extension === ".webp";#' packages/packer/src/pack.ts
grep -q 'extension === ".webp"' packages/packer/src/pack.ts
(cd packages/packer && deno task pack "$POB_TAG" "$GAME")

# 3) 이 사이트용 시작 페이지로 바꾸고, 사이트 루트(/)를 가정한 경로를 하위 경로로 고치기
cp "$HERE/index.html" packages/driver/index.html
cp "$HERE/pob-run.ts" packages/driver/src/js/pob-run.ts
cp "$HERE/vite.config.ts" packages/driver/vite.gacha.config.ts
# root.zip을 받는 동안 받은 양을 시작 페이지에 알리게 합니다 (못 넣으면 경고만).
python3 "$HERE/progress_patch.py" packages/driver/src/js/broker.ts
# root.zip 주소는 같은 PoB 버전이면 배포해도 그대로라, Cloudflare(poe.gomdolit.com)가 4시간 동안 캐시한 옛 파일을
# 계속 내려줍니다 (한글 패치·문법 변환을 고쳐 다시 배포해도 반영되지 않음). 주소 뒤에 root.zip 내용의 해시를 붙여서
# 내용이 바뀌면 주소도 바뀌게 합니다. 내용이 같으면 주소가 같아 캐시를 그대로 씁니다.
ROOT_ZIP_HASH="$(sha256sum "packages/packer/r2/games/$GAME/versions/$POB_TAG/root.zip" | cut -c1-16)"
sed -i "s#fetch(\`\${assetPrefix}/root.zip\`)#fetch(\`\${assetPrefix}/root.zip?v=$ROOT_ZIP_HASH\`)#" packages/driver/src/js/broker.ts
grep -q "root.zip?v=$ROOT_ZIP_HASH\`" packages/driver/src/js/broker.ts
sed -i 's#loadFont("/#loadFont(import.meta.env.BASE_URL + "#' packages/driver/src/js/renderer/text.ts
sed -i 's#new URL("/texture2ddecoder/#new URL(import.meta.env.BASE_URL + "texture2ddecoder/#' packages/driver/src/js/bc7.ts
grep -q 'loadFont(import.meta.env.BASE_URL' packages/driver/src/js/renderer/text.ts
grep -q 'import.meta.env.BASE_URL + "texture2ddecoder/' packages/driver/src/js/bc7.ts
curl -fsSL "https://cdn.jsdelivr.net/npm/coi-serviceworker@${COI_VERSION}/coi-serviceworker.min.js" \
  -o packages/driver/public/coi-serviceworker.min.js

(cd packages/driver && POB_BASE="$BASE" POB_TAG="$POB_TAG" POB_GAME="$GAME" deno run -A npm:vite build --config vite.gacha.config.ts)

# 4) 결과 모으기
rm -rf "$OUT"
mkdir -p "$OUT"
cp -r packages/driver/dist-gacha/. "$OUT/"
# 디버그용 wasm 부속 파일은 올리지 않습니다.
find "$OUT" -name '*.debug.wasm' -delete

DATA="$OUT/data/games/$GAME/versions/$POB_TAG"
mkdir -p "$DATA"
cp -r "packages/packer/r2/games/$GAME/versions/$POB_TAG/." "$DATA/"
rm -f "$DATA/.pack-input.sha256"

du -sh "$OUT" "$DATA/root.zip"
