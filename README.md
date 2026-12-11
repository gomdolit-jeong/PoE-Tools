# PoE Tools

한글로 쓰는 Path of Exile 도구 모음입니다. 빌드 뽑기, 브라우저용 Path of Building(한글 툴팁), 군단주얼탐색기가 있습니다.
(예전 이름: PoE Build Gacha, PoE KR Tools)

**👉 바로 가기: https://poe.gomdolit.com/PoE-Tools/**

- **빌드 뽑기**: "운명 뽑기" 버튼을 누르면 주사위가 굴러가고, Path of Exile 1의 직업, 전직, 주요 스킬 젬을 무작위로 뽑아 줍니다.
- 누를 때마다 완전히 새로 뽑습니다.
- **프레시아 리그** 체크 시 Legacy of Phrecia 전직(19종)에서 뽑고, 이동기도 추천합니다.
- PoE 2 빌드 뽑기는 개발 예정입니다. PoE 2용 Path of Building은 첫 화면의 **Path of Building 2 열기**로 엽니다 (사이트의 `pob2/`).
  - 같은 `tools/pob/build.sh`에 게임 `poe2`를 줘서 빌드합니다 ([PathOfBuilding-PoE2](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2), 버전은 `POB2_TAG`, 패시브 트리는 최신 2개만).
  - 한글 툴팁·화면 글자는 PoE 1과 같은 `korean_tooltips.py`로 넣고, 데이터만 `tools/poe2/`를 씁니다 (`tools/crawl_poe2_korean.py`).
    - 아이템 옵션 문장·아이템·젬 이름: [Exiled Exchange 2](https://github.com/Kvan7/Exiled-Exchange-2)(MIT)의 영어·한국어 데이터 (RePoE의 PoE 2 판에는 한국어가 없음)
    - 패시브 트리: poe2db 트리 데이터 한국어판 (노드 번호별, 버전은 스크립트의 `TREE_VERSION`)
    - PoE 1에만 있는 화면(계정 가져오기 일부, 팅크처 등)은 영어로 남습니다.
- 첫 화면 아래에 **이번 리그 추천 스타터 빌드** 목록이 있습니다.
  - 검증된 스타터 빌드: [Mobalytics](https://mobalytics.gg/poe/starter-builds) 검증 빌드를 직업별로 모음
  - 많이 하는 빌드 TOP 10: [poe.ninja](https://poe.ninja/poe1/builds) 현재 리그 전직 + 스킬 순위
  - 배포할 때와 1시간마다 `tools/crawl_starter_builds.py`가 새로 받아옵니다. 실패하면 저장소에 있는 마지막 목록을 씁니다.
  - 리그 이름은 공식 패치 노트에서 읽고, 한글 이름(예: 움브라의 마녀단)은 [카카오게임즈 한국 패치 노트](https://poe.kakaogames.com/forum/view-forum/patch-notes)의 같은 버전 글에서 읽습니다.
  - 목록 위의 **PoE 1 / PoE 2** 버튼으로 게임을 바꿉니다. PoE 2는 같은 파일의 `poe2` 키에 있습니다.
    - 검증된 스타터 빌드: [Mobalytics PoE 2](https://mobalytics.gg/poe-2/starter-builds) (한글 전직·직업 이름은 [poe2db](https://poe2db.tw/kr/))
    - 많이 하는 전직 TOP 10: [poe.ninja PoE 2](https://poe.ninja/poe2/builds). 전직+스킬 순위는 공개 JSON이 없어서 전직 순위만 보여 줍니다.
    - 정규 리그와 이벤트 리그가 함께 열려 있을 때는 Mobalytics 최신 패치 태그의 머리글자(예: `0.5.5 FR` → Forbidden Rites)로 리그를 고릅니다.

- 뽑기 결과에서 **Path of Building**을 바로 열 수 있습니다.
  - 뽑힌 직업·전직·주요 스킬(프레시아면 이동기까지)이 들어간 PoB 코드를 만듭니다. 패시브 트리와 장비는 비어 있습니다.
  - 사이트의 `pob/`에 브라우저용 PoB를 직접 올립니다. [pob-web](https://github.com/atty303/pob-web)(MIT)의 실행기로 [PoB Community](https://github.com/PathOfBuildingCommunity/PathOfBuilding) 원본을 그대로 돌립니다.
  - 툴팁에 한글을 덧붙입니다 (`tools/pob/korean_tooltips.py`). 계산용 영어 문장은 그대로 둡니다.
    - 패시브 트리: 한글 이름·설명 (poedb, `tools/timeless_korean.json`)
    - 아이템: 이름 아래에 고유·기본 아이템 한글 이름, 옵션 줄마다 한글 문장 (RePoE의 게임 번역, `tools/crawl_korean_stats.py` → `tools/korean_stats.json`·`tools/korean_items.json`)
    - 젬: 툴팁의 스킬 이름 아래에 한글 이름 (RePoE)
    - 왼쪽 능력치 목록 이름과 위쪽 탭 버튼은 한글로 바꿉니다 (`tools/pob/korean_ui.json`, 그릴 때만 바꿔서 계산에는 영향 없음)
    - 한글 데이터는 하루 한 번(UTC 0시 배포)과 push할 때 새로 받고, 실패하면 저장소 파일을 씁니다.
  - 한글 입력: PoB 화면은 캔버스라 한글 입력기가 켜지지 않아서, PoB에서 입력칸을 누르면 한글 입력 창이 뜨고(PoB `EditControl.lua`에 넣은 신호, `korean_tooltips.py`), 거기서 한글을 치고 Enter를 누르면 그 칸에 들어갑니다 (`tools/pob/pob-run.ts`). 창에서 자동으로 열기를 끌 수 있고, 그때는 오른쪽 아래 **한글 입력** 버튼으로 엽니다. 그 위의 **← PoE Tools 홈으로** 버튼으로 사이트 첫 화면에 돌아갑니다. 아이템 목록 검색은 한글 이름·옵션 문장으로도 찾습니다.
  - 처음 열 때 PoB 데이터 약 200MB를 받습니다. pobb.in 불러오기·캐릭터 가져오기처럼 외부 사이트에 접속하는 기능은 동작하지 않을 수 있습니다.
  - 용량을 줄이려고 패시브 트리는 최신 정규 리그 2개(3.30, 3.29)와 최신 프레시아(3.28 alternate)만 넣습니다(`tools/pob/trim_pob.py`). 다른 버전으로 저장된 빌드는 최신 트리로 열립니다.
  - 배포할 때 GitHub Actions가 `tools/pob/build.sh`로 빌드합니다. PoB 버전(`POB_TAG`)과 pob-web 버전은 이 파일에 고정되어 있고, 올릴 때는 `PobCode.cs`의 트리 버전과 `timeless-tree.json`도 같이 확인합니다.

- 첫 화면의 **군단주얼탐색기**(`/timeless`)에서 군단 주얼을 직접 골라 볼 수 있습니다.
  - 주얼 종류(찬란한 허영심, 치명적인 긍지, 잔인한 속박, 호전적인 신념, 고상한 오만, 영웅적인 비극), 정복자, 시드를 고르고 트리 지도에서 소켓을 누릅니다.
  - 고른 소켓의 대형 반경을 크게 그리고, 반경 안 주요·핵심·작은 패시브가 무엇으로 바뀌는지 한글로 보여 줍니다. 계산 규칙은 PoB(`PassiveSpec.lua`)와 같습니다.
  - PoB는 찍힌 소켓의 주얼만 변환을 보여 주므로, PoB로 열 때는 직업 시작점(기본은 가장 가까운 직업)에서 소켓까지 가장 짧은 경로를 찍습니다.
  - 데이터 (모두 배포할 때 GitHub Actions가 새로 만듭니다. 실패하면 한글·트리 지도는 저장소 파일을 쓰고, 변환표는 빠집니다)
    - `tools/crawl_timeless_korean.py` → `tools/timeless_korean.json`: poedb의 한글 이름·설명. 너무 적게 읽히면 기존 파일을 둡니다.
    - `tools/build_timeless_tree.py` → `wwwroot/data/timeless-tree.json`: PoB `TreeData/<PobCode.TreeVersion>/tree.lua`의 노드 좌표와 한글 이름
    - `tools/build_timeless_luts.py` → `wwwroot/data/timeless/`: PoB 변환표를 소켓별로 자른 것 (약 33MB라 저장소에 넣지 않음. 로컬에서 볼 때는 PoB 소스 폴더를 주고 직접 실행)
  - PoB 버전(`POB_TAG`)이나 `PobCode.TreeVersion`을 올리면 다음 배포에서 위 데이터가 그 버전으로 다시 만들어집니다.

- 첫 화면의 **지도 정규식 만들기**(`/maps`)에서 창고·상점 검색창에 붙여 넣을 지도 정규식을 만듭니다.
  - 지도 옵션마다 피하기(있으면 빼기)·원하기(있어야 표시)를 고르고, 아틀라스 획득물·아이템 희귀도·무리 규모 등 머리 줄 최소 수치를 넣습니다. 한글(카카오)·영문 클라이언트 중 고릅니다.
  - 고른 조건은 브라우저(localStorage)에 저장됩니다. 250자를 넘으면 경고합니다.
  - 정규식 규칙은 PoE 거래소 앱(PoE_TradeSearch)의 지도 탐색기와 같습니다 (`Core/MapRegex.cs`).
  - 옵션 목록 `wwwroot/data/map-mods.json`은 `tools/build_map_mods.py`가 거래소 옵션 데이터(영문·카카오)와 `tools/map_explorer.json`으로 만듭니다. 공식 사이트 `/api/`는 robots.txt에서 자동 수집을 금지하므로 배포 때 다시 만들지 않고, 리그가 바뀌면 거래소 앱이 받아 둔 파일로 직접 다시 만들어 넣습니다.
- 첫 화면 PoE 2 칸의 **경로석·서판 정규식**(`/maps2`)은 같은 페이지의 "PoE 2 경로석"·"PoE 2 서판" 탭입니다.
  - 경로석: 등급 범위, 부활 횟수(0이면 옵션 6개 이상), 희귀도, 타락 여부, 머리 줄(아이템 희귀도·경로석 출현 확률·무리 규모 등) 최소 수치, 옵션(일반·모독) 피하기/원하기.
  - 서판: 종류(하나라도), 잔여 사용 횟수 최소값, 옵션(공통·종류별) 피하기/원하기.
  - 옵션 목록 `wwwroot/data/poe2-map-mods.json`은 `python tools/build_poe2_map_mods.py`가 poe2db(영문·한글 게임 파일 문구)와 Exiled Exchange 2 옵션 데이터로 만듭니다. 패치(특히 2026-12-11 1.0)로 옵션이 바뀌면 다시 실행해 넣어 주세요.

## 실행

```bash
dotnet run --project PoETools.Web --launch-profile http
```

`main`에 push하면 GitHub Actions가 GitHub Pages로 배포합니다 (Settings → Pages → Source: GitHub Actions).

## 구조

- `PoETools.Web/Core/PoeData.cs` — 직업·전직·스킬·이동기 목록
- `PoETools.Web/Core/BuildGacha.cs` — 무작위 뽑기
- `PoETools.Web/Pages/Home.razor` — 화면과 주사위 효과
- `PoETools.Web/Core/PobCode.cs` — 뽑기 결과·군단 주얼 → PoB 코드
- `PoETools.Web/Core/TimelessJewel.cs` — 군단 주얼 목록, 트리 데이터, 소켓까지 경로
- `PoETools.Web/Core/TimelessChanges.cs` — 시드별 패시브 변화 계산
- `PoETools.Web/Pages/Timeless.razor` — 군단 주얼 페이지
- `tools/pob/` — 브라우저용 PoB 빌드 (배포 때만 빌드, 로컬 실행에는 없음)

This is a fan project, not affiliated with Grinding Gear Games.
