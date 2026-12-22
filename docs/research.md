# 조사 기록

## 2026-12-01 — 3.30.0 (Covens) 리그의 장비 크래프팅 변화

출처: agy 조사(3.30.0 패치 노트 forum 4013680, poewiki, poedb 인용), poedb·RePoE·poe.ninja로 직접 확인한 것은 [확인]으로 표시.

- 리그 기믹 자체는 희귀 장비 제작 수단을 새로 추가하지 않음 (Fate 카드, Viscera/Wickerman).
- **Foulborn 엑잘티드/제왕/확장의 오브** (3.30.0d부터 일반 드롭) [확인: poedb, poe.ninja 시세 있음]
  - poedb 설명: "높은 레벨 옵션이 더 잘 나오는" 엑잘. 낮은 티어를 얼마나 막는지 정확한 수치는 확인 못 함 → 계산기 미반영.
- **작업대 부분 고정** [확인: RePoE crafting_bench_options]
  - 접두어 1개 / 접미어 1개 속성 변경 불가: 신성한 오브 1개
  - 접두어 2개 / 접미어 2개 속성 변경 불가: 신성한 오브 2개
  - 그쪽 옵션 수가 고정 개수보다 많으면 무작위로 고정됨 (그 이하이면 전부 고정과 같음).
- **전체 고정 비용** [확인: RePoE] 무기 신성 4 + 신성화 1, 방어구·화살통 신성 4 + 축복 4, 장신구 신성 4 + 엑잘 8.
- "공격/주문 옵션 붙지 않음" 메타 옵션이 무효화의 오브를 더 이상 막지 않음.
- 작업대 "희귀 아이템 옵션 3개/1개 다시 굴리기"(카오스 3/8개, 3.29.0 추가) [확인: RePoE] — 정확한 동작은 확인 못 함 → 미반영.
- 수확: 저항·피해 종류 바꾸기 비용 변경(생기 결정 두 종류 300씩). 태그 재구성 비용은 변경 보고 없음 [확인: poedb 원예 작업대 표와 계산기 값 일치].
- 에센스·화석·베일드·엘드리치: 제작 동작 변경 보고 없음.
- Modifier Tier Rating 개편은 드롭·Rog·Kingsmarch에만 해당, 일반 크래프팅 확률과 무관.
- 확인 못 한 것: 패치 노트 전문, Foulborn 오브 수치, 개별 옵션 가중치 조정 (RePoE 데이터를 매 배포 때 새로 받으므로 가중치는 자동 반영).

## 2026-12-01 — 3.30 패치의 군단 주얼 변경 확인

출처: 공식 패치 노트 포럼(3.30.0 forum 4013680 ~ 3.30.0e forum 4021247, 15개 글 모두 확인), PoB GitHub 릴리스·커밋. agy는 2회 모두 시간 초과로 응답 없음 → 직접 확인.

- **3.30.0 본 패치에만 군단 주얼 변경이 있음.** 3.30.0 핫픽스부터 3.30.0e(11-30)까지는 군단 주얼 관련 변경 없음.
- Heroic Tragedy(영웅적 비극) 패시브 수치 변경:
  - Starlight Swig(별빛 한 모금): 플라스크 사용 시 수호 회복 확률 15% → 10%
  - Regenerative Runes(재생하는 룬): "수호가 깨지면 철 플라스크 충전 2" → "철 플라스크 효과 20% 증가"
  - Celestial Mathematics(천공의 수학, 키스톤): 수호의 25% → 15% 추가 냉기 피해
  - 그 밖에 판매가(Ancient Orb), 드롭처(Olroth), 점술 카드 변경 — 시드 결과와 무관.
- [확인] 사이트가 쓰는 PoB v2.68.1 LegionPassives.lua와 tools/timeless_korean.json(한글) 모두 새 수치로 반영돼 있음.
- PoB 최신은 v2.69.0(11-25). 군단 데이터 차이는 LegionPassives.lua의 statOrder 번호뿐(242줄 전부) → 시드 결과·문장 영향 없음. 군단 주얼 때문에 PoB를 올릴 필요는 없음.

### [2026-12-04] 분열의 오브 규칙 (PoE 3.30)
- **핵심 결론 및 설계 방향:** 옵션 4개 이상 레어에서 명시 옵션 하나를 균등 무작위로 균열(작업대 옵션 포함, 메타 옵션 무시). 계산기는 "목표 하나만 맞춘 옵션 4개 레어 → 분열(1/4) → 균열 베이스에서 나머지"를 어려운 목표 2개까지 비교함.
- **적용 근거/주의사항:** agy 조사(1회). 영향력·이미 균열·타락·합성 아이템에는 못 씀. 균열 아이템은 일반으로 못 되돌려서 비명 미만 에센스는 못 쓰고, 정제하면 균열 옵션 1개짜리는 매직이 됨. 3.20 이후 동작 변경 없음, 한글 이름 "분열의 오브".

### [2026-12-04] PoE 2 군단 주얼 시드 데이터 공개 여부 (PathOfBuilding-PoE2 v0.23.1 / dev)
- **핵심 결론 및 설계 방향:** PoE 2 시드→주요 패시브 변환표는 공개된 곳이 없음 (PoB-PoE2에 LUT 파일 없음, PassiveSpec.lua의 정복 처리도 `todo: update once we get seed data`로 막혀 있음). 그래서 /timeless2는 시드 계산 없이 반경 안 노드 수·정복자별 핵심 패시브(확정)·죽지 않는 증오 공물 합계·후보 목록만 보여 줌.
- **적용 근거/주의사항:** poe2db에 PoE 1에 없는 숨은 값 `local unique jewel alternate tree internal revision`이 있고, poe2ref·timelessjewelcalculator.online(Phase 1 미리보기)도 시드 계산 불가로 안내. 반경은 PoB-PoE2 Data.lua 기준 매우 넓은 반경 1500 × PassiveTreeJewelDistanceMultiplier 1.2 = 1800. 데이터는 tools/build_timeless2_tree.py로 tree.json·LegionPassives.lua에서 만들고, 후보별 확률(가중치)은 PoB 데이터에 없어 넣지 않음.

### [2026-12-04] PoE 2 PoB 한글 데이터 출처 (PathOfBuilding-PoE2 v0.23.1)
- **핵심 결론 및 설계 방향:** RePoE의 PoE 2 판(repoe-fork.github.io/poe2)은 영어만 있고, 카카오 거래소 API는 이 환경에서 접속 불가. 옵션 문장·아이템·젬 이름은 Exiled Exchange 2(MIT)의 `renderer/public/data/{en,ko}/stats.ndjson·items.ndjson`, 패시브 트리는 poe2db `data/passive-skill-tree/0.5/data_kr.json`을 씀 (`tools/crawl_poe2_korean.py` → `tools/poe2/`).
- **적용 근거/주의사항:** EE2 stats는 같은 `ref`의 영어·한국어 matchers가 같은 순서로 짝지어 있고 숫자는 `#`, 부호(+)는 빠짐 → KoreanMods.lua 자리 목록 세 번째 값 2(PoB 줄 부호 그대로)를 추가. 한국어 `#` 순서는 영어와 같다고 가정. PoE 2 PoB는 트리 파일 모양(`[id]={`, `name="…"`)과 툴팁 코드 일부가 달라서 `korean_tooltips.py`의 POE2_ANCHORS·POE2_REPLACEMENTS로 대체 자리를 둠. poe2db 트리 버전은 PoB KEEP_TREES 최신과 맞출 것.

### [2026-12-04] PoE 2 스타터 빌드 출처 (Mobalytics PoE 2 GraphQL, poe.ninja poe2)
- **핵심 결론 및 설계 방향:** Mobalytics `https://mobalytics.gg/api/poe-2/v1/graphql/query`에 PoE 1과 같은 문서 쿼리를 쓰되 루트 필드 `poe2`, 입력 타입 `Poe2StructDocumentInputBySlug`, slug `starter-builds`로 받는다 (직접 호출로 확인). 빌드 주소는 `https://mobalytics.gg/poe-2/profile/{user}/builds/{slug}` (브라우저로 확인).
- **적용 근거/주의사항:** poe.ninja `poe2/api/data/build-index-state`는 전직 순위만 주고 전직+스킬은 protobuf(`/poe2/api/builds/{version}/search`)라 쓰지 않는다. PoE 2는 정규·이벤트 리그가 동시에 status 0이라 패치 태그 머리글자로 고른다. 2026-12-11 1.0 출시(새 리그) 뒤 태그 형식이 바뀌면 첫 리그로 폴백된다(agy 조사, 미검증). Mobalytics 페이지 자체는 봇에 403이고 API는 열려 있다.


### [2026-12-04] PoE 2 군단 주얼 패시브 한글 이름·설명 출처 (poe2db kr)
- **핵심 결론 및 설계 방향:** 군단 패시브 한글은 poe2db(kr) `Heroic_Tragedy`·`Undying_Hate` 문서의 "무궁한 주얼 Passive" 탭(카드 안 `a.AlternatePassiveSkills` 이름 + `*Mod` 줄)에서 뽑아 `tools/poe2/korean_legion.json`(영어 이름 → 한글)에 둔다. 트리 노드는 기존 `tools/poe2/korean_tree.json`(노드 번호)을 쓴다.
- **적용 근거/주의사항:** 주얼 문서 목록에 `Buried Animosity`(묻힌 적개심)가 빠져 있어 개별 문서에서 보충했다. 능력치 노드 공물(+3)은 따로 없어서 작은 공물(+5) 문장의 숫자만 바꾼다. 영어 이름은 영문·숫자만 남겨 비교(작은따옴표 차이 흡수).

### [2026-12-04] PoB 입력칸 한글 바로 입력 (pob-web 7f25457, pob.co.kr 방식 참고)
- **핵심 결론 및 설계 방향:** PC에서는 PoB 화면(`#window [tabindex]`, contenteditable) 안에 1px 숨긴 textarea를 두고 포커스를 옮겨 입력기를 켠다. 조합 중인 키(isComposing·Process·229·한/영)는 문서 캡처 단계에서 막아 PoB로 안 보내고, compositionupdate마다 앞서 보낸 글자와 비교해 Backspace + 새 글자를 가짜 keydown으로 보낸다 (`tools/pob/pob-run.ts`의 addDirectKoreanInput). 터치 기기는 기존 "한글 입력" 창을 쓴다.
- **적용 근거/주의사항:** pob-web KeyboardHandler가 컨테이너에서 모든 keydown을 preventDefault해서 그대로 두면 조합이 깨진다. pob.co.kr은 지우기에 U+E000을 쓰지만(Lua 쪽 처리로 추정, 미확인) 여기서는 EditControl의 한글 한 글자 Backspace 패치를 쓴다. 마우스 클릭·휠 때 드라이버가 컨테이너에 focus()를 다시 걸면 focus 이벤트에서 숨긴 칸으로 되돌린다.

### [2026-12-06] 웹 지도 정규식 페이지 (PoE_TradeSearch MapRegexBuilder 이식, 3.30)
- **핵심 결론 및 설계 방향:** 거래소 앱의 `MapRegexBuilder`를 그대로 `Core/MapRegex.cs`로 옮기고, 옵션 목록(`MapModCatalog.Build`)은 `tools/build_map_mods.py`가 미리 만든 `data/map-mods.json`(옵션 384개, 목록 밖 지도 줄 영문 76·한글 75)을 읽는다.
- **적용 근거/주의사항:** RePoE `mods.json`의 3.30 지도 옵션 text에는 "increased Atlas Drops in this Area" 줄이 붙어 있지만 거래소 문구에는 없다(머리 줄로 합쳐 보이는 것으로 추정). 그래서 게임 화면 글자와 같은 거래소 문구를 쓴다. 공식 `/api/`는 robots.txt 금지라 CI에서 받지 않고 거래소 앱 캐시로 직접 만든다. 게임 안 동작은 앱과 같이 미검증.
- **추가 (점술 카드 머리 줄 한글):** 지도 옵션 384개는 모두 카카오 거래소 공식 한글 문구가 있어 목록은 클라이언트 언어와 상관없이 한글 위주로 보인다. "More Divination Cards" 머리 줄의 한글 문구는 RePoE(stat_translations에 없음, ClientStrings 미제공)·poedb에서 찾지 못했고 agy도 형제 줄 패턴으로 "점술 카드 더 많음"을 추정만 함(1회차 응답 없음, 2회차 추정). 확인 전까지 한글 정규식에서는 계속 뺀다.

### [2026-12-06] PoE 2 경로석·서판 정규식 (poe2db 0.5 게임 문구, EE2 stats)
- **핵심 결론 및 설계 방향:** 옵션 목록은 `tools/build_poe2_map_mods.py`가 poe2db us/kr(경로석 옵션·모독 옵션 표, 서판별 문서)과 EE2 stats en/ko로 만든다(경로석 57개, 서판 종류 8개·옵션 82개). 게임 화면 문구는 poe2db 기준(서판 횟수 줄 영문 "10 uses remaining"/"1 use remaining", 한글 "잔여 사용 횟수 10회" - EE2의 "사용 횟수 #회 남음"과 다름). 덤 효과 줄(경로석 더 많음·효율 등)은 옵션 줄에 안 보이고 머리 줄로 합쳐져서 머리 줄 최소 수치로 고른다.
- **적용 근거/주의사항:** poe2.re(veiset/poe.re, AGPL)의 한글 조각이 자모로 풀려 있어 게임 검색이 자모 단위로 비교하는 것으로 추정 → 조각이 다른 줄과 겹치는지는 자모로 풀어 검사하고 출력은 완성형(어느 쪽이든 맞음). poe2.re 데이터·코드는 결과 비교에만 썼다. 단수/복수 문구는 둘 다 덮게 묶었다. 게임 안 동작, 250자 제한, 자모 비교 여부, 한글 등급 표기 "(15등급)", 횟수 최대치는 미검증. 다른 옵션 문구 안에 통째로 들어 있는 옵션(예: "몬스터의 효율 #% 증가")은 정확히 구분 못 한다. 1.0(2026-12-11) 패치 노트가 나오면 목록을 다시 만들 것(agy 조사 1회).

### [2026-12-07] 액트 가이드 (poe2db·poedb kr 액트 문서, exile-leveling 경로 / PoE 2 0.5, PoE 1 3.30)
- **핵심 결론 및 설계 방향:** 지역 배치는 들어갈 때마다 바뀌어서(poe2db G1_WorldMap Topologies에 클리어펠만 6가지) 지도 대신 "깨는 순서" 타임라인으로 만든다. 단계마다 지역·처치할 보스·여기서 끝나는 퀘스트(필수·선택·전직 시험·리그 콘텐츠, 보상)·영구 보상을 보여 준다. `tools/build_act_guide.py`가 `data/act-guide.json`을 만들고 배포 때 하루 한 번 다시 받는다. 화면은 `/act-guide`(`?game=poe1`), 체크는 localStorage `act-guide-v3`.
- **순서 출처:** PoE 2는 poe2db us 액트·막간 문서의 커뮤니티 위키 공략 제목(h2) 순서와 "Bosses/Quests" 링크(위키 문장은 CC BY-NC-SA라 순서·링크만 씀). PoE 1은 exile-leveling(MIT) routes/act-N.txt의 리그 시작 경로(`#ifdef LEAGUE_START·BANDIT_KILL·LIBRARY`)를 따라 {enter}·{waypoint}·{logout}·{portal}·{kill}·Hand in {quest}로 방문 순서를 만든다. 퀘스트는 마지막으로 나오는 방문(끝내거나 보고하는 곳)에 붙이고, 순서 자료에 없는 퀘스트는 kr 퀘스트 문서의 단계별 `Area:` 중 마을이 아닌 마지막 지역에 붙인다. 할 일 없는 재방문(마을 왕복)은 뺀다.
- **적용 근거/주의사항:** 지역·보스·보상·퀘스트 종류는 kr 문서 표 기준. 아이콘이 리그 기믹(Ritual·VaalIncursion·Expedition·Delirium 등)이면 Normal이어도 "리그 콘텐츠". 표에 링크가 없는 보스 한글 이름은 보스 문서 `itemName`에서 받는다. poe2db 위키의 액트 3·4 퀘스트 링크가 적고, PoE 1 경로는 스피드런용이라 선택 지역(악취 나는 웅덩이 등)이 빠져 "경로 밖"으로 남는다. 이렇게 붙인 위치가 실제 게임과 같은지, poe2db kr의 "잃어버린 류트" 보상(특화의 서+패시브 2)이 위키(무기 세트 포인트 2)와 다른 점은 미검증. PoE 2 액트 5는 지역 표가 비어 있어 뺐다. 1.0(2026-12-11) 뒤 문서 모양이 바뀌면 크롤러가 실패하고 저장소 파일을 쓴다.

### [2026-12-07] 액트 지역 레이아웃 자료 (Exile UI Act-Decoder, Mobalytics·Campaign Codex / PoE 1·PoE 2 0.5)
- **핵심 결론 및 설계 방향:** 지역은 완전 랜덤이 아니라 고정 레이아웃 변형 몇 개 중 하나가 나오고, PoE 2는 시드에 따라 회전·좌우 반전·입출구 교체가 붙는다(Mobalytics/Campaign Codex 분석, 표본 지역당 30~40개). 그래서 "보스는 늘 북쪽", "강을 따라가면 출구" 같은 텍스트 팁이 성립한다. 우리 가이드에는 이미지 대신 지역별 텍스트 팁(`tools/act_guide_tips.json`)을 직접 써서 넣는 방향이 안전하다.
- **출처별 형태:** Exile UI(Lailloken, MIT) `img/GUI/act-decoder/zones`(PoE 1, 138지역)·`zones 2`(PoE 2, 80지역)에 내부 지역 ID(`1_1_2`, `g1_5` 등) 이름의 미니맵 윤곽 + 게임 아이콘 jpg가 있고 `file-list*.json`, 레이아웃 갱신은 `layouts` 브랜치. 이름 규칙 `<지역ID> <변형>_<세부>.jpg`(흰 테두리=미니맵 단서로 판별, 주황=예시). Mobalytics "Campaign Layout Guide Act 1~4"는 지역별 확신도·경로·단서 텍스트+이미지(저작권 Mobalytics/Campaign Codex, 재사용 불가).
- **적용 근거/주의사항:** Exile UI 이미지는 저장소가 MIT여도 게임 미니맵·아이콘을 담고 있어 그대로 올리면 GGG 자산 재배포가 되고, 출처 표기·작성자 허락 없이 쓰기 어렵다(미검증: 이미지에 MIT가 적용되는지). 0.5·1.0에서 레이아웃이 바뀌면 팁도 낡는다. poe2wiki Area 문서는 봇 차단으로 못 읽음.
- **[2026-12-07 추가] 텍스트 팁 적용:** PoE 2 액트 1~4는 Mobalytics 레이아웃 가이드(Campaign Codex 분석)의 사실만 우리말로 새로 써서, PoE 1 액트 1~10은 JusKillmeQik/PoE-Leveling-Guide(MIT, 3.25 빌드 폴더 `Act N/notes.txt`)를 옮겨 `tools/act_guide_tips.json`에 넣었다. PoE 1은 같은 지역이 액트 1·6 등에 다시 나와 키를 `poe1/aN/지역`으로 쓰고, 크롤러는 `게임/액트/지역` → `게임/지역` 순으로 찾는다. 출처·MIT 저작권 표시는 액트 가이드 아래 안내문에 넣었다. 막간 이야기는 레이아웃 자료가 없어 비워 뒀고, 0.5·1.0 레이아웃 변경 반영 여부는 미검증.

### [2026-12-08] PoB 나머지 화면 글자·젬 툴팁 한글화 (PoB v2.68.1, PoB-PoE2 v0.23.1, RePoE gems)
- **핵심 결론 및 설계 방향:** 버튼·안내문·옵션 창·확인 창·아이템/젬 툴팁 항목 이름은 `korean_screens.json`의 `ui_text`(파일별 원본 글자 → 한글)로, 그리기용 줄(컨트롤 생성, AddLine, 팝업, label=, 여러 줄 호출의 글자 한 줄)에서만 바꾼다. `==`/`~=` 비교에 쓰인 글자는 건드리지 않는다. 장비 칸 이름은 계산·저장 키라서 ItemSlotControl 그리기에서만 바꾼다. PoE 1 젬 설명·태그·레벨별 효과 문장은 RePoE `gems.min.json`·`Korean/gems.min.json`의 `active_skill.description`, `per_level.stat_text`(같은 키끼리 짝)로 `tools/korean_gems.json`을 만들어 영어 줄 아래에 붙인다.
- **적용 근거/주의사항:** PoB 툴팁은 "Equipping"/"Removing"이 든 줄에서 비교 묶음을 새로 시작해서, 한글 머리글("^7이 아이템을 …")도 보도록 Tooltip.lua를 함께 고쳤다. 값으로 비교하는 목록(트리 아래 "Custom", 아이템 목록 "Any slot·Any type·Any league", 정렬 "Sort by …"의 통계 이름)은 영어로 둔다. "Vaal Arc of Oscillating"처럼 PoB가 "Vaal " + 변형 젬 이름으로 만드는 이름은 게임 데이터에 없어서 그릴 때 "바알 " + 변형 젬 한글 이름으로 만든다. PoE 2는 젬 설명 한국어 데이터가 없어 젬 툴팁 항목 이름까지만 바꾼다. Lua 실행·실제 화면은 이 PC에서 확인하지 못했다.
- **[2026-12-08 추가] 위쪽 드롭다운(직업·전직·혈맹·로드아웃):** 값이 직업 찾기·로드아웃 비교에 쓰여서 `korean_screens.json`의 `dropdown_labels`로 DropDownControl이 그릴 때만 바꾼다(목록에서 글자를 쳐서 찾는 중엔 영어). PoE 1 이름은 poedb 한국어 트리(classes·alternate_ascendancies, PoB 트리와 순서 같음), PoE 2 이름은 사이트 `starter-builds.json`의 poe2db `koreanNames`에서 가져왔다. PoE 2의 Warbringer·Invoker·Acolyte of Chayula는 한글 이름 자료가 없어 영어로 둔다.

### [2026-12-11] PoE 2 경로석 옵션 개수·희귀도·타락 조건 (poe2.re 0.5.5.10, EE2 client_strings)
- **핵심 결론 및 설계 방향:** 게임 검색은 줄마다 따로 맞춰서 옵션 줄 수를 셀 수 없다. 대신 경로석은 옵션이 많을수록 부활 횟수가 줄어(6개 이상 = 0) "Revives Available: N"/"부활 횟수: N" 줄로 고른다. 희귀도는 "Rarity: Rare"/"아이템 희귀도: 희귀" 줄, 타락은 "Corrupted"/"타락" 줄. 영문 출력("le: 0", "y: (n|m)", "corr"/"!corr")은 poe2.re 출력과 같다.
- **적용 근거/주의사항:** 한글 줄 이름은 EE2 client_strings(ko)의 WAYSTONE_REVIVES·RARITY·RARITY_*·CORRUPTED. 한글 옵션 줄에 "횟수"가 있어 "활 횟수: "로 잡는다. 6·7·8개(바알 타락 시 최대 8개, agy 조사)는 모두 부활 0이라 구분 못 한다. 옵션 수별 부활 횟수 표와 게임 안 동작은 미검증. 서판은 이런 줄이 없어 옵션 개수로 고를 수 없다.

### [2026-12-11] PoE 2 1.0 출시와 새 PoB의 한글 패치 자리 (PoB-PoE2 v0.25.0, PoB v2.69.1)
- **핵심 결론 및 설계 방향:** PoE 2 1.0이 2026-12-12 04:00 KST(12-11 11:00 PST)에 출시된다(웹 기사 다수로 확인). PoB-PoE2 v0.25.0(트리 1_0)과 PoB v2.69.1이 나와 있다(GitHub releases로 확인). v0.25.0은 Lua 표를 `{ 0, 0, 72, 20 }`처럼, `..`를 띄어 쓰도록 바뀌었다. 그래서 `korean_tooltips.py`는 원문이 없으면 중괄호 안쪽을 띄어 쓴 모양(`spaced_replacement`)도 찾는다.
- **적용 근거/주의사항:** v0.25.0 원본에는 `+=`·`?`·`|` 같은 LuaJIT 밖 문법이 있다(loadstring 실패, 한글 패치와 무관). pob-web 드라이버가 이 문법을 돌리는지는 배포해 보고 확인해야 한다. 리그 이름 "Conquerors of Wraeclast"·"레이클라스트의 정복자들"은 agy 조사 결과일 뿐 공식 출처는 미확인이다.

### [2026-12-12] 새 PoB의 확장 Lua 문법과 pob-web 실행기 (PoB-PoE2 v0.25.0, pob-web 7f25457 / atty303/lua afbf5f5)
- **핵심 결론 및 설계 방향:** pob2를 v0.25.0으로 올린 뒤 "PoB를 시작하지 못했어요: Start offset -1 is outside the bounds of the buffer"로 시작이 안 됐다. pob-web의 version.json도 PoE2 v0.24.0·v0.25.0, PoE1 v2.69.0·v2.69.1을 "failed"로 표시한다. 새 PoB는 `continue`, `a?.b`·`a?.[k]`, `|x| -> 식` 문법을 쓰는데 pob-web의 Lua(5.2 기반)는 복합 대입(`+=`, `..=` 등)만 지원한다. 그래서 빌드 때 `tools/pob/lua_compat.py`로 세 문법을 `goto continue_N`(+ 반복문 끝 `::continue_N::`), `(a and a.b)`, `function(x) return 식 end`로 바꾼다.
- **적용 근거/주의사항:** 복합 대입 지원은 atty303/lua 커밋 afbf5f5(“support LuaJIT compound assignments”)에서 확인했다. `goto continue`처럼 라벨 이름인 continue는 건드리지 않는다. `a?.b`의 `a`는 두 번 계산되지만 PoB 코드의 해당 자리는 모두 부작용 없는 변수·필드다. 변환 결과(+ 복합 대입까지 바꾼 사본)는 LuaJIT 문법 검사를 모두 통과했다. "Start offset -1" 오류가 이 문법 때문이라는 것과 pob-web에서 실제로 도는지는 배포 후 확인해야 한다. pob-web이 나중에 이 문법을 지원하면 변환은 할 일이 없어진다.

### [2026-12-12] poe.gomdolit.com의 PoB root.zip 캐시와 1.0 트리 .webp (Cloudflare, pob-web packer)
- **핵심 결론 및 설계 방향:** poe.gomdolit.com(Cloudflare)은 root.zip을 `max-age=14400`으로 캐시해서, 같은 버전 주소(`versions/v0.25.0/root.zip`)로 다시 배포해도 옛 파일(문법 변환 전)을 4시간 내려줬다. build.sh가 broker.ts의 root.zip 주소에 root.zip 내용 해시(`?v=…`)를 붙인다. 쿼리가 다르면 Cloudflare도 캐시 MISS로 원본을 받는 것을 확인했다. 또 PoE 2 1.0 트리는 그림을 .webp로 써서, 묶음 도구(pack.ts)의 그림 확장자에 .webp를 더한다.
- **적용 근거/주의사항:** COOP/COEP 헤더를 붙인 로컬 중계 서버로 확인했다. GitHub 원본을 쓰면 v0.25.0이 한글 화면·트리 1_0으로 시작했고, Cloudflare를 거치면 ModParser `?` 오류가 났다. 사이트 주소는 `poe.gomdolit.com/PoE-Tools/…`이고, `poe.gomdolit.com/pob2/…`는 없는 경로다. 콘솔의 DataCloneError(pob-web 이슈 #234)는 시작을 막지 않았다.

### [2026-12-12] PoE 2 1.0 스킬·고유 아이템 한글 이름 보충 (poe2db us/kr 목록, EE2 stats 형식 변경)
- **핵심 결론 및 설계 방향:** EE2 items에 없는 이름(무기·전직·고유 아이템이 주는 스킬, 새 고유 아이템)은 poe2db `Skill_Gems·Support_Gems·Spirit_Gems·Unique_item` 문서의 us·kr 판을 같은 링크 주소(`/us|kr/<주소>`)끼리 짝지어 채운다(EE2가 우선). 출처에서 빠진 옛 이름(구 보조 젬 단계 등)은 PoB에 남아 있어 기존 `korean_items.json` 번역을 유지한다. v0.25.0 기준 남은 영어 이름: 스킬 21개(대부분 템플릿·옛 스킬), 고유 1개(The Road Warrior).
- **적용 근거/주의사항:** poe2db 주소는 아포스트로피를 빼서(`Eshteras_Path`) 영어 이름은 주소가 아니라 us 판 표시 글자를 쓴다. 고유 아이템 링크 안 `span.uniqueName`만 쓰고 그림만 있는 링크는 건너뜀. EE2 stats.ndjson에 `{"resolve":…, "stats":[…]}` 묶음 줄이 생겨 풀어서 읽음. 또 "Allocates #"·"# to Level of all # Skills"처럼 matchers가 여러 개인 줄은 언어마다 순서가 달라 기존 순서 짝짓기가 엉뚱한 한글(예: Brain Freeze→"올빼미의 유대")을 붙였으므로 `value`로 짝짓는다.

### [2026-12-18] PoB 버전 올리기 (PoE1 v2.68.1 → v2.69.1, PoE2 v0.25.0 → v0.26.0)
- **핵심 결론 및 설계 방향:** 두 버전 모두 트리 버전(3_30, 1_0·0_5)은 그대로라 KEEP_TREES·PobCode.cs는 바꾸지 않는다. pob-web은 고정 커밋 뒤로 version.json만 바뀌어 그대로 둔다. v2.69.1에 `(식)?.:lower()`처럼 `?.` 뒤에 메서드 호출이 오는 문법이 새로 나와 lua_compat.py가 `(식 and 식:lower())`로 바꾸게 했다. 로드아웃 관리 창이 새 파일 `Classes/BuildSetListControl.lua`(PoE2 v0.26.0에도 있음)로 옮겨져 ui_text·ui_blocks에 추가했고, 위쪽 로드아웃 목록에 "^7^7Manage" 항목이 생겼다.
- **적용 근거/주의사항:** pob-web version.json은 v2.69.0·v2.69.1을 "failed"로 표시한다(이유 미확인). PoE2 한글화 경고는 v0.25.0과 같았다. Lua 실행·실제 화면은 이 PC에서 확인하지 못해 배포 뒤 pob/·pob2/에서 빌드를 열어 계산까지 되는지 봐야 한다.
- **[2026-12-23 추가] PoE2 v0.27.0:** 한글화 경고는 v0.26.0과 같고, 새 문법은 모두 lua_compat.py가 변환했다. 1_0 트리의 노드가 바뀌어 `build_timeless2_tree.py`로 `timeless2-tree.json`을 다시 만들었다(배포에서 자동으로 만들지 않으므로 POB2_TAG를 올릴 때마다 직접 돌려야 함). pob-web은 v0.24.0~v0.27.0을 모두 "failed"로 표시하지만 v0.25.0은 이미 배포에 쓰고 있다.

### [2026-12-23] 군단 주얼 최근 패치 확인 (PoE 1 3.30.0f, PoE 2 1.0.0c / PoB-PoE2 v0.27.0)
- **핵심 결론 및 설계 방향:** PoE 2 1.0에서 반경 주얼의 반경이 30% 줄었다(기존·고유 주얼 포함). PoB-PoE2도 PassiveTreeJewelDistanceMultiplier를 1.2 → 0.84로 바꿔 매우 넓은 반경은 1800이 아니라 1500 × 0.84 = 1260이다. 핵심·주요 후보 구성은 그대로고 Forceful Energies만 "관통 확률 10%" → "초과 관통 확률 +10%"로 바뀌었다. 시드 변환표는 v0.27.0·dev에도 없다. PoE 1은 3.30.0f까지 추가 변경 없음.
- **적용 근거/주의사항:** PoE 1은 공식 포럼 원문, PoE 2 1.0.0은 GitHub 영문 사본(jackietieu)과 PoB 값으로 확인. PoE 2 1.0.0a~c는 정리 글(outputlag, 12-16)로만 봤다. 공식 PoE 2 패치 노트는 pathofexile2.com/community로 옮겨졌고 스크립트로는 본문을 못 읽는다.

### [2026-12-23] PoE 2 1.0 경로석·서판 정규식 점검 (poe2db 1.0.0C, EE2 1.0 데이터)
- **핵심 결론 및 설계 방향:** 옵션 목록은 0.5와 같다(경로석 57, 서판 종류 8·옵션 82). "부활 0 = 옵션 6개 이상"은 1.0에서 맞지 않는 예시가 있어 버튼을 "부활 0회"로 바꿨다. 경로석에 새로 생긴 "Monster Level: 79"/"몬스터 레벨" 줄을 다른 줄 목록에 넣었다.
- **적용 근거/주의사항:** EE2 `renderer/specs/Parser/items.ts` 예시: 타락 안 된 6옵션 = 부활 2, 타락 6옵션·8옵션 = 부활 0. 1.0.0 패치 노트에 부활 횟수 변경은 없어 원인은 미확인. EE2 stats.ndjson은 같은 글자 옵션을 `{"resolve", "stats": [...]}`로 묶는 줄이 생겨 풀어서 읽는다.

### [2026-12-23] PoB-PoE2 v0.27.0의 const 선언과 배포 전 실행 확인 (PoB-PoE2 v0.27.0)
- **핵심 결론 및 설계 방향:** v0.27.0부터 `const a, b = 식` 선언을 써서(Item.lua 1곳, CalcOffence.lua 3곳) 배포된 pob2가 문법 오류로 깨졌다. lua_compat.py가 `local`로 바꾸게 했다.
- **적용 근거/주의사항:** lua_compat.py는 모르는 문법을 경고 없이 지나치므로 빌드 성공만으로는 확인이 안 된다. 앱 내장 브라우저는 서비스 워커를 등록하지 못해 github.io의 PoB가 뜨지 않지만, COOP(same-origin)/COEP(require-corp) 헤더를 붙여 주는 로컬 중계 서버로 열면 실행된다. 이때 root.zip만 고친 것으로 바꿔 주면 배포 전에 새 PoB를 실제로 실행해 볼 수 있다.
