"""PoB 툴팁에 한글을 덧붙입니다 (계산용 영어 문장은 그대로 둡니다).

사용법: python3 tools/pob/korean_tooltips.py <PoB 저장소 폴더> <timeless_korean.json> [korean_stats.json]
1) 패시브 트리 툴팁
- src/Data/KoreanPassives.lua: 영어 이름 → 한글 이름·설명 표
  - 트리의 주요·핵심 패시브: 이름과 설명 (poedb, tools/crawl_timeless_korean.py)
  - 군단 주얼이 바꿔 넣는 패시브: 이름만 (설명은 시드마다 수치가 달라서 넣지 않음)
- src/Classes/PassiveTreeView.lua: 노드 툴팁의 효과 줄 아래에 한글 블록을 그리는 코드를 넣습니다.
2) 화면 글자 (tools/pob/korean_ui.json)
- src/Data/KoreanUI.lua: 왼쪽 능력치 목록 이름 → 한글 (그릴 때만 바꿈)
- src/Modules/Build.lua: 능력치 이름 그리는 곳과 위쪽 탭 버튼 글자를 한글로 바꿉니다.
- src/Classes/EditControl.lua: 한글을 한 글자 단위로 지우고, 붙여넣은 한글을 "?"로 바꾸지 않습니다.
- 계산 탭·설정 탭 (tools/pob/korean_screens.json도 KoreanUI.lua에 넣음): CalcSectionControl.lua·CalcsTab.lua·
  CalcSections.lua(칸 머리글)·ConfigTab.lua에서 칸 제목, 줄 이름, 질문, 목록 항목을 한글로 그리고, 검색은 영어·한글 모두 됩니다.
- 가져오기 탭 (korean_screens.json의 import): ImportTab.lua의 화면 글자를 원본 글자 그대로 한글로 바꿉니다.
- 계산 탭 자세히 보기 표 (korean_screens.json의 breakdown → Data/KoreanBreakdown.lua): CalcBreakdownControl.lua가
  표를 그릴 때만 머리글, 능력치 이름, 값 단위, 비고, 출처 이름을 한글로 바꿉니다.
- 스킬 탭 (korean_screens.json의 skills, skills_lists): SkillsTab.lua·SkillListControl.lua의 화면 글자와 목록 항목.
- 클러스터 주얼 패시브: 게임 번역의 "# Added Passive Skill is …"에서 한글 이름을 KoreanPassives.lua에 넣고,
  아이템 툴팁 아래 패시브 이름·효과 줄에 한글 줄을 붙입니다.
3) 아이템 툴팁 (korean_stats.json을 줄 때, 같은 폴더의 korean_items.json도 씀)
- src/Data/KoreanMods.lua: 옵션 줄(숫자를 #로 바꾼 모양) → 한글 문장 틀 표와 번역 함수 (RePoE, tools/crawl_korean_stats.py)
- src/Data/KoreanItems.lua: 기본·고유 아이템의 영어 이름 → 한글 이름
- src/Classes/ItemsTab.lua: 아이템 이름 아래에 한글 이름을, 옵션 줄마다 아래에 한글 줄을 넣습니다.
- src/Classes/GemTooltip.lua: 젬 툴팁의 스킬 이름 아래에 한글 이름을 넣습니다.
- src/Classes/ItemDBControl.lua: 아이템 목록 검색어에 한글이 있으면 한글 이름·옵션 문장에서도 찾습니다.
- src/Classes/ItemsTab.lua·DropDownControl.lua: 아이템 제작의 접두·접미 옵션 목록을 한글로 보여 줍니다.
- src/Modules/Common.lua·CalcSetup.lua·Build.lua, src/Classes/SkillsTab.lua: 소켓 그룹 목록·주요 스킬 목록·소켓 그룹 툴팁의
  젬 이름을 한글로 보여 줍니다.
- tools/korean_gems.json이 있으면 src/Data/KoreanGems.lua와 GemTooltip.lua: 젬 태그·설명·효과 줄 아래에 한글 줄을 붙입니다.
4) 나머지 화면 글자 (korean_screens.json의 ui_text, ui_blocks)
- 위쪽·아래쪽 버튼 줄, 빌드 목록, 트리·아이템·파티·메모 탭, 옵션 창, 확인 창, 아이템·젬 툴팁의 항목 이름을
  그리기용 줄에서만 한글로 바꿉니다. 장비 칸 이름(ItemSlotControl.lua)은 그릴 때만 바꿉니다. PoE 1·2가 같은 표를 씁니다.

PoB를 올렸는데 넣을 자리를 못 찾으면 경고만 하고 그 부분은 건너뜁니다 (PoB는 영어로 정상 동작).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# AddNodeTooltip에서 노드 효과 줄을 그리는 반복문. 이 바로 뒤에 한글 블록을 넣습니다.
ANCHOR = """		for i, line in ipairs(mNode.sd) do
			addModInfoToTooltip(mNode, i, masteryColor..line)
		end
"""

KOREAN_BLOCK = """		-- PoE Tools: 한글 이름·설명 (tools/pob/korean_tooltips.py)
		if gachaKoreanPassives == nil then
			local ok, list = pcall(LoadModule, "Data/KoreanPassives")
			gachaKoreanPassives = ok and type(list) == "table" and list or false
		end
		-- 노드 번호로 먼저 찾고(작은 패시브는 같은 이름이라도 효과가 다름), 없으면 이름으로 찾습니다.
		local korean = gachaKoreanPassives and gachaKoreanPassives[mNode.id]
		if not korean or korean.en ~= mNode.dn then
			korean = gachaKoreanPassives and gachaKoreanPassives[mNode.dn]
		end
		if korean then
			tooltip:AddLine(10, "")
			tooltip:AddLine(fontSizeBig, "^xE8C46A" .. korean.name, "FONTIN")
			local koreanStats = korean.stats or {}
			if #koreanStats == 0 and mNode.sd then
				-- 클러스터 주얼 패시브처럼 설명이 없으면 영어 효과 줄을 게임 번역으로 바꿉니다.
				if gachaKoreanModLine == nil then
					local ok, translate = pcall(LoadModule, "Data/KoreanMods")
					gachaKoreanModLine = ok and type(translate) == "function" and translate or false
				end
				koreanStats = { }
				for _, line in ipairs(mNode.sd) do
					local koreanLine = gachaKoreanModLine and gachaKoreanModLine(line)
					if koreanLine then t_insert(koreanStats, koreanLine) end
				end
			end
			for _, koreanLine in ipairs(koreanStats) do
				tooltip:AddLine(fontSizeBig - 2, "^xBFB39C" .. koreanLine, "FONTIN")
			end
		end
"""


# 패시브 트리 아래 검색칸: 영어 노드 이름을 비교한 바로 뒤에 한글 이름·설명(KoreanPassives)도 비교합니다.
TREE_SEARCH_ANCHOR = """	-- Check node name
	err, needMatches = PCall(search, node.dn:lower(), needMatches)
	if err then return false end
	if #needMatches == 0 then
		return true
	end
"""

TREE_SEARCH_BLOCK = """	-- PoE Tools: 한글 이름·설명으로도 찾습니다 (tools/pob/korean_tooltips.py)
	if gachaKoreanPassives == nil then
		local ok, list = pcall(LoadModule, "Data/KoreanPassives")
		gachaKoreanPassives = ok and type(list) == "table" and list or false
	end
	local korean = gachaKoreanPassives and gachaKoreanPassives[node.id]
	if not korean or korean.en ~= node.dn then
		korean = gachaKoreanPassives and gachaKoreanPassives[node.dn]
	end
	if korean then
		for _, text in ipairs({ korean.name, unpack(korean.stats or { }) }) do
			err, needMatches = PCall(search, text:lower(), needMatches)
			if err then return false end
			if #needMatches == 0 then
				return true
			end
		end
	end
"""


# 아이템 툴팁에서 옵션 줄을 그리는 곳. 이 바로 뒤에 한글 줄을 넣습니다.
ITEM_ANCHOR = """						for _ = 1, variantCount do
							tooltip:AddLine(fontSizeBig, formattedModLine, "FONTIN SC", modLine)
						end
"""

ITEM_BLOCK = """						-- PoE Tools: 옵션 줄의 한글 (tools/pob/korean_tooltips.py)
						if gachaKoreanModLine == nil then
							local ok, translate = pcall(LoadModule, "Data/KoreanMods")
							gachaKoreanModLine = ok and type(translate) == "function" and translate or false
						end
						local koreanLine = gachaKoreanModLine and gachaKoreanModLine(formattedModLine)
						if koreanLine then
							tooltip:AddLine(fontSizeBig - 2, "^xBFB39C" .. koreanLine, "FONTIN SC")
						end
"""

# 아이템 툴팁에서 이름(고유 아이템 이름·기본 아이템)을 그리는 곳. 이 바로 뒤에 한글 이름 줄을 넣습니다.
NAME_ANCHOR = """	-- Item name
	if item.title then
		tooltip:AddLine(fontSizeTitle, rarityCode..item.title, "FONTIN SC")
		tooltip:AddLine(fontSizeTitle, rarityCode..item.baseName:gsub(" %(.+%)",""),"FONTIN SC")
	else
		tooltip:AddLine(fontSizeTitle, rarityCode..item.namePrefix..item.baseName:gsub(" %(.+%)","")..item.nameSuffix, "FONTIN SC")
	end
"""

NAME_BLOCK = """	-- PoE Tools: 아이템 한글 이름 (고유 아이템 이름 · 기본 아이템). 희귀 아이템의 무작위 이름은 번역하지 않습니다.
	if gachaKoreanItemNames == nil then
		local ok, names = pcall(LoadModule, "Data/KoreanItems")
		gachaKoreanItemNames = ok and type(names) == "table" and names or false
	end
	if gachaKoreanItemNames then
		local koreanNames = { }
		local koreanTitle = item.title and gachaKoreanItemNames[item.title]
		local koreanBase = gachaKoreanItemNames[(item.baseName:gsub(" %(.+%)", ""))]
		if koreanTitle then t_insert(koreanNames, koreanTitle) end
		if koreanBase then t_insert(koreanNames, koreanBase) end
		if koreanNames[1] then
			tooltip:AddLine(fontSizeBig, "^xBFB39C" .. table.concat(koreanNames, " · "), "FONTIN SC")
		end
	end
"""

# 젬 툴팁 제목(스킬 이름). 젬 이름도 KoreanItems.lua에 들어 있습니다.
GEM_ANCHOR = """		tooltip:AddLine(fontSizeTitle, colorCodes.GEM .. grantedEffect.name, "FONTIN SC")
"""

GEM_BLOCK = """		-- PoE Tools: 젬 한글 이름 (tools/pob/korean_tooltips.py)
		if gachaKoreanItemNames == nil then
			local ok, names = pcall(LoadModule, "Data/KoreanItems")
			gachaKoreanItemNames = ok and type(names) == "table" and names or false
		end
		if gachaKoreanItemNames and gachaKoreanItemNames[grantedEffect.name] then
			tooltip:AddLine(fontSizeBig, "^xBFB39C" .. gachaKoreanItemNames[grantedEffect.name], "FONTIN SC")
		end
"""

# 아이템 목록(고유 아이템 등) 검색의 마지막 "못 찾았으면 빼기" 직전. 여기서 한글 이름·옵션으로도 찾습니다.
SEARCH_ANCHOR = """		if not found then
			return false
		end
	end
	return true
"""

SEARCH_BLOCK = """		-- PoE Tools: 검색어에 한글이 있으면 한글 이름·옵션 문장에서도 찾습니다 (tools/pob/korean_tooltips.py)
		local koreanQuery = self.controls.search.buf
		if not found and koreanQuery:find("[\\128-\\255]") then
			if gachaKoreanItemNames == nil then
				local ok, names = pcall(LoadModule, "Data/KoreanItems")
				gachaKoreanItemNames = ok and type(names) == "table" and names or false
			end
			if gachaKoreanModLine == nil then
				local ok, translate = pcall(LoadModule, "Data/KoreanMods")
				gachaKoreanModLine = ok and type(translate) == "function" and translate or false
			end
			if (mode == 1 or mode == 2) and gachaKoreanItemNames then
				local koreanName = (gachaKoreanItemNames[item.title or ""] or "") .. " "
					.. (gachaKoreanItemNames[((item.baseName or ""):gsub(" %(.+%)", ""))] or "")
				found = koreanName:find(koreanQuery, 1, true) ~= nil
			end
			if not found and (mode == 1 or mode == 3) and gachaKoreanModLine then
				for _, modLines in ipairs({ item.enchantModLines, item.implicitModLines, item.explicitModLines }) do
					for _, line in pairs(modLines) do
						local koreanLine = gachaKoreanModLine(line.line)
						if koreanLine and koreanLine:find(koreanQuery, 1, true) then
							found = true
							break
						end
					end
					if found then break end
				end
			end
		end
"""

# 아이템 제작의 접두·접미 옵션 목록(ItemsTab.lua UpdateAffixControl): 목록을 만든 바로 뒤에서 줄마다 한글 이름
# (koreanLabel)을 붙입니다. 줄 이름은 옵션 문장을 "/"로 이은 것이라 문장마다 번역하고, 하나라도 없으면 영어로 둡니다.
AFFIX_ANCHOR = """		if #lastSeries.modList == 2 then
			lastSeries.label = lastSeries.label:gsub("%(%-?[%d%.]+%-%-?[%d%.]+%)", "#"):gsub("%-?%d+%.?%d*", "#")
			lastSeries.haveRange = true
		end
	end
"""
AFFIX_BLOCK = """	-- PoE Tools: 옵션 목록 줄마다 한글 이름을 붙입니다. 그릴 때만 쓰고 계산은 영어 label을 씁니다 (tools/pob/korean_tooltips.py)
	if gachaKoreanModLine == nil then
		local ok, translate = pcall(LoadModule, "Data/KoreanMods")
		gachaKoreanModLine = ok and type(translate) == "function" and translate or false
	end
	if gachaKoreanModLine then
		for _, entry in ipairs(control.list) do
			if type(entry) == "table" and entry.label then
				local parts = { }
				for part in entry.label:gmatch("[^/]+") do
					-- 표의 키는 "+#"를 "#"로 적습니다 (예: "+# to maximum Life" → "# to maximum Life").
					local korean = gachaKoreanModLine((part:gsub("%+#", "#")))
					if not korean then
						parts = nil
						break
					end
					parts[#parts + 1] = korean
				end
				entry.koreanLabel = parts and #parts > 0 and table.concat(parts, " / ") or nil
			end
		end
	end
"""

# 드롭다운(DropDownControl.lua)이 줄 이름을 그릴 때 koreanLabel이 있으면 그것을 씁니다.
# 목록 안에서 글자를 쳐서 찾는 중에는 영어로 찾고 강조하므로 영어로 그립니다.
DROPDOWN_PATCHES = [
    # 닫힌 상자에 보이는 고른 값
    ("\t\t\tselLabel = selItem.label\n",
     "\t\t\tselLabel = selItem.koreanLabel or selItem.label -- PoE Tools: 한글 이름\n"),
    # 펼친 목록의 줄
    ("\t\t\t\t\tlabel = listVal.label\n\t\t\t\t\tdetail = listVal.detail\n",
     "\t\t\t\t\tlabel = (not self:IsSearchActive() and listVal.koreanLabel) or listVal.label -- PoE Tools: 한글 이름\n"
     "\t\t\t\t\tdetail = listVal.detail\n"),
    # 펼친 목록 폭 계산
    ("\t\t\t\tline = line.label or \"\"\n",
     "\t\t\t\tline = line.koreanLabel or line.label or \"\" -- PoE Tools: 한글 이름\n"),
]


# 스킬 젬 이름: 소켓 그룹 목록·주요 스킬 목록·소켓 그룹 툴팁에서 한글 이름만 보여 줍니다 (없는 이름은 영어 그대로).
# 젬을 찾고 비교하는 코드는 grantedEffect.name(영어)을 그대로 쓰고, 화면에 그릴 글자만 바꿉니다.
# 젬 이름 입력칸(GemSelectControl)은 입력 중에는 영어로 검색하고, 입력하지 않을 때와 펼친 목록에서만 한글을 보여 줍니다.
GEM_NAME_HELPER = """-- PoE Tools: 젬 이름을 그릴 때만 한글로 바꿉니다 (tools/pob/korean_tooltips.py)
function gachaKoreanGem(name)
	if gachaKoreanItemNames == nil then
		local ok, names = pcall(LoadModule, "Data/KoreanItems")
		gachaKoreanItemNames = ok and type(names) == "table" and names or false
	end
	if not name or not gachaKoreanItemNames then return name end
	local korean = gachaKoreanItemNames[name]
	-- "Vaal Arc of Oscillating"처럼 PoB가 "Vaal " + 변형 젬 이름으로 만든 이름은 게임 데이터에 따로 없습니다.
	if not korean and name:sub(1, 5) == "Vaal " and gachaKoreanItemNames[name:sub(6)] then
		korean = "바알 " .. gachaKoreanItemNames[name:sub(6)]
	end
	return korean or name
end

-- PoE Tools: 아이템 목록에 그릴 이름. item.name("고유 이름, 기본 아이템" 또는 "접두 기본 아이템 접미")에서
-- 고유 이름과 기본 아이템만 한글로 바꿉니다. 희귀 아이템의 무작위 이름과 마법 아이템의 접두·접미는 영어 그대로 둡니다.
function gachaKoreanItemName(item)
	local name = item and item.name
	if not name then return name end
	gachaKoreanGem(nil)
	local names = gachaKoreanItemNames
	if not names then return name end
	if item.title and names[item.title] and name:sub(1, #item.title) == item.title then
		name = names[item.title] .. name:sub(#item.title + 1)
	end
	local base = item.baseName and item.baseName:gsub(" %(.+%)", "")
	if base and names[base] then
		local s, e = name:find(base, 1, true)
		if s then
			name = name:sub(1, s - 1) .. names[base] .. name:sub(e + 1)
		end
	end
	return name
end

"""

GEM_NAME_PATCHES = [
    # 소켓 그룹 이름(displayLabel): 스킬 탭 소켓 그룹 목록, 주요 스킬 그룹 목록, 비교 탭에 쓰입니다. 화면 표시에만 쓰는 값입니다.
    ("Modules/CalcSetup.lua",
     'group.displayLabel = (group.displayLabel and group.displayLabel..", " or "") .. grantedEffect.name',
     'group.displayLabel = (group.displayLabel and group.displayLabel..", " or "") .. gachaKoreanGem(grantedEffect.name)'),
    # 주요 스킬 목록 (한 그룹에 액티브 스킬이 여럿일 때)
    ("Modules/Build.lua",
     "label = colourCoded or activeSkill.activeEffect.grantedEffect.name })",
     "label = colourCoded or gachaKoreanGem(activeSkill.activeEffect.grantedEffect.name) })"),
    # 소켓 그룹 툴팁의 "Active Skill #1:" 아래 젬 줄
    ("Classes/SkillsTab.lua",
     "\t\t\t\tdata.skillColorMap[skillEffect.grantedEffect.color],\n\t\t\t\tskillEffect.grantedEffect.name,\n",
     "\t\t\t\tdata.skillColorMap[skillEffect.grantedEffect.color],\n\t\t\t\tgachaKoreanGem(skillEffect.grantedEffect.name),\n"),
    # 같은 툴팁의 소환수 스킬 줄
    ("Classes/SkillsTab.lua",
     "\t\t\t\tdata.skillColorMap[activeEffect.grantedEffect.color],\n\t\t\t\tactiveEffect.grantedEffect.name,\n",
     "\t\t\t\tdata.skillColorMap[activeEffect.grantedEffect.color],\n\t\t\t\tgachaKoreanGem(activeEffect.grantedEffect.name),\n"),
    # 같은 툴팁의 "Inactive Gems:" 줄
    ("Classes/SkillsTab.lua",
     "\t\t\t\t(gemInstance.grantedEffect and gemInstance.grantedEffect.name) or (gemInstance.gemData and gemInstance.gemData.name) or gemInstance.nameSpec,\n",
     "\t\t\t\tgachaKoreanGem((gemInstance.grantedEffect and gemInstance.grantedEffect.name) or (gemInstance.gemData and gemInstance.gemData.name) or gemInstance.nameSpec),\n"),
    # 스킬 탭 젬 이름 입력칸: 입력 중이 아닐 때 보이는 글자(EditControl의 inactiveText). buf는 영어 그대로 둡니다.
    ("Classes/GemSelectControl.lua",
     "\tself.skillsTab = skillsTab\n\tself.gems = { }\n",
     "\tself.skillsTab = skillsTab\n"
     "\tself.inactiveText = function(buf) return gachaKoreanGem(buf) end -- PoE Tools: 한글 젬 이름\n"
     "\tself.gems = { }\n"),
    # 같은 칸의 펼친 목록: 영어로 검색하므로 "한글  영어"로 함께 보여 줍니다.
    ("Classes/GemSelectControl.lua",
     '\t\t\tlocal gemText = gemData and gemData.name or "<No matches>"\n',
     '\t\t\tlocal gemText = gemData and gemData.name or "<No matches>"\n'
     '\t\t\tif gemData and gachaKoreanGem(gemData.name) ~= gemData.name then -- PoE Tools: 한글 젬 이름\n'
     '\t\t\t\tgemText = gachaKoreanGem(gemData.name) .. "  ^8" .. gemData.name\n'
     '\t\t\tend\n'),
]

# 아이템 이름: 아이템 탭의 장착 칸 목록·내 아이템 목록·고유 아이템 목록·공유 아이템 목록 (그릴 때만, item.name은 영어 그대로).
ITEM_NAME_PATCHES = [
    ("Classes/ItemListControl.lua",
     "return colorCodes[item.rarity] .. item.name .. used",
     "return colorCodes[item.rarity] .. gachaKoreanItemName(item) .. used"),
    ("Classes/ItemDBControl.lua",
     "return colorCodes[item.rarity] .. item.name\n",
     "return colorCodes[item.rarity] .. gachaKoreanItemName(item)\n"),
    ("Classes/SharedItemListControl.lua",
     "return colorCodes[item.rarity] .. item.name\n",
     "return colorCodes[item.rarity] .. gachaKoreanItemName(item)\n"),
    # 장착 칸 드롭다운: 줄을 표로 넣어 koreanLabel로 그리고, 목록 안 검색은 영어 label로 합니다.
    ("Classes/ItemSlotControl.lua",
     "t_insert(self.list, colorCodes[item.rarity]..item.name)",
     "t_insert(self.list, { label = colorCodes[item.rarity]..item.name, koreanLabel = colorCodes[item.rarity]..gachaKoreanItemName(item) })"),
]


# 화면 글자·젬 이름 바꾸기(GEM_NAME_PATCHES, SCREEN_PATCHES)에서 PoE 2 PoB의 모양이 다른 곳: PoE 1 원문 → (PoE 2 원문, 바꿀 글자)
POE2_REPLACEMENTS = {
    'group.displayLabel = (group.displayLabel and group.displayLabel..", " or "") .. grantedEffect.name':
        ('group.displayLabel = (group.displayLabel and group.displayLabel..", " or "") .. (gemName or grantedEffect.name)',
         'group.displayLabel = (group.displayLabel and group.displayLabel..", " or "") .. gachaKoreanGem(gemName or grantedEffect.name)'),
    "label = colourCoded or activeSkill.activeEffect.grantedEffect.name })":
        ("label = colourCoded or self.calcsTab.calcs.getActiveSkillDisplayName(activeSkill) })",
         "label = colourCoded or gachaKoreanGem(self.calcsTab.calcs.getActiveSkillDisplayName(activeSkill)) })"),
    "\t\t\t\tdata.skillColorMap[skillEffect.grantedEffect.color],\n\t\t\t\tskillEffect.grantedEffect.name,\n":
        ("\t\t\t\tskillEffect.srcInstance.nameSpec or skillEffect.grantedEffect.name,\n",
         "\t\t\t\tgachaKoreanGem(skillEffect.srcInstance.nameSpec or skillEffect.grantedEffect.name),\n"),
    "\t\t\t\tdata.skillColorMap[activeEffect.grantedEffect.color],\n\t\t\t\tactiveEffect.grantedEffect.name,\n":
        ("\t\t\t\tdata.skillColorMap[activeEffect.grantedEffect.color] or colorCodes.NORMAL,\n\t\t\t\tactiveEffect.grantedEffect.name,\n",
         "\t\t\t\tdata.skillColorMap[activeEffect.grantedEffect.color] or colorCodes.NORMAL,\n\t\t\t\tgachaKoreanGem(activeEffect.grantedEffect.name),\n"),
    # PoB-PoE2 v0.25.0: 중괄호 안쪽과 `..` 앞뒤를 띄어 씁니다.
    'DrawStringWidth(14, "VAR", varData.label) > 228 and 12 or 14}, "^7"..varData.label)':
        ('DrawStringWidth(14, "VAR", varData.label) > 228 and 12 or 14 }, "^7" .. varData.label)',
         'DrawStringWidth(14, "VAR", gachaKoreanText(varData.label)) > 228 and 12 or 14 }, "^7" .. gachaKoreanText(varData.label))'),
    # PoB v2.69부터 장비 칸 목록 항목이 표 모양입니다.
    "t_insert(self.list, colorCodes[item.rarity]..item.name)":
        ("t_insert(self.list, { label = colorCodes[item.rarity]..item.name })",
         "t_insert(self.list, { label = colorCodes[item.rarity]..item.name, koreanLabel = colorCodes[item.rarity]..gachaKoreanItemName(item) })"),
    '"VAR BOLD", "^8"..(subSec.label or ""))':
        ('"VAR BOLD", "^8"..subSec.label)', '"VAR BOLD", "^8"..gachaKoreanText(subSec.label))'),
    '"VAR BOLD", textColor..(subSec.label or "")..":")':
        ('"VAR BOLD", textColor..subSec.label..":")', '"VAR BOLD", textColor..gachaKoreanText(subSec.label)..":")'),
    '"RIGHT_X", 16, "VAR", textColor..rowData.label.."^7:")':
        ('"RIGHT_X", 16, "VAR", textColor..rowData.label..":")', '"RIGHT_X", 16, "VAR", textColor..gachaKoreanText(rowData.label)..":")'),
}


def poe2_replacement(text: str, old: str, new: str) -> tuple[str, str]:
    """PoE 1 원문이 없고 PoE 2 원문이 있으면 PoE 2 쪽 (원문, 바꿀 글자)를 돌려줍니다."""
    if old not in text and old in POE2_REPLACEMENTS and POE2_REPLACEMENTS[old][0] in text:
        return POE2_REPLACEMENTS[old]
    return spaced_replacement(text, old, new)


# PoB-PoE2 v0.25.0부터 표 글자를 `{0, 0, 72, 20}` 대신 `{ 0, 0, 72, 20 }`처럼 중괄호 안쪽을 띄어 씁니다.
INLINE_TABLE = re.compile(r"\{(?! )([^{}\n]+?)(?<! )\}")


def spaced_braces(code: str) -> str:
    return INLINE_TABLE.sub(r"{ \1 }", code)


def spaced_replacement(text: str, old: str, new: str) -> tuple[str, str]:
    """원문이 없고 중괄호 안쪽을 띄어 쓴 모양이 있으면 그 모양으로 (원문, 바꿀 글자)를 돌려줍니다."""
    if old not in text:
        spaced = spaced_braces(old)
        if spaced != old and spaced in text:
            return spaced, spaced_braces(new)
    return old, new


def patch_gem_names(src: Path) -> None:
    common = src / "Modules" / "Common.lua"
    common.write_text(GEM_NAME_HELPER + common.read_text(encoding="utf-8"), encoding="utf-8")
    for title, patches in (("스킬 젬 이름", GEM_NAME_PATCHES), ("아이템 목록 이름", ITEM_NAME_PATCHES)):
        done, missing = 0, []
        for rel, old, new in patches:
            path = src / rel
            text = path.read_text(encoding="utf-8")
            old, new = poe2_replacement(text, old, new)
            if text.count(old) == 1:
                path.write_text(text.replace(old, new), encoding="utf-8")
                done += 1
            else:
                missing.append(f"{rel}: {old.strip()[:50]}")
        print(f"한글 화면 글자: {title} ({done}곳)")
        if missing:
            print(f"경고: 찾지 못해 영어로 둔 곳: {missing}")


BREAKDOWN_HELPER = """-- PoE Tools: 계산 탭 "자세히 보기" 표의 글자를 그릴 때만 한글로 바꿉니다 (tools/pob/korean_tooltips.py)
-- 표에 들어 있는 값(영어)은 그대로 두고, DrawString/DrawStringWidth에 넘기는 글자만 바꿉니다.
function gachaKoreanBreakdown(text)
	if type(text) ~= "string" or text == "" then return text end
	if gachaKoreanBreakdownWords == nil then
		local ok, words = pcall(LoadModule, "Data/KoreanBreakdown")
		gachaKoreanBreakdownWords = ok and type(words) == "table" and words or false
		if gachaKoreanPassives == nil then
			local okPassives, list = pcall(LoadModule, "Data/KoreanPassives")
			gachaKoreanPassives = okPassives and type(list) == "table" and list or false
		end
		gachaKoreanGem(nil)
	end
	local words = gachaKoreanBreakdownWords
	if not words then return text end
	-- 능력치·표 글자 → 젬·아이템 이름 → 패시브 이름 → 계산·설정 탭 글자 순서로 찾습니다.
	local function lookup(body)
		local found = words[body] or (gachaKoreanItemNames and gachaKoreanItemNames[body])
		if found then return found end
		local passive = gachaKoreanPassives and gachaKoreanPassives[body]
		if passive then return passive.name end
		if gachaKoreanText then
			local korean = gachaKoreanText(body)
			if korean ~= body then return korean end
		end
	end
	local function one(part)
		local color, body = part:match("^(%^x%x%x%x%x%x%x)(.*)$")
		if not color then color, body = part:match("^(%^%d)(.*)$") end
		if not color then color, body = "", part end
		local found = lookup(body)
		if found then return color .. found end
		-- "+15 base", "21% more" 같은 값
		local num, kind = body:match("^([%+%-]?[%d%.]+%%?) (%a+)$")
		if num and words["#" .. kind] then return color .. num .. " " .. words["#" .. kind] end
		-- "3 Power Charges" 같은 개수 + 이름 → "권능 충전 3"
		local count, counted = body:match("^(%d+) (.+)$")
		local countedKorean = counted and lookup(counted)
		if countedKorean then return color .. countedKorean .. " " .. count end
		-- "Despair (3 stacks)" 같은 저주 중첩
		local named, stacks = body:match("^(.+) %((%d+) stacks?%)$")
		local namedKorean = named and lookup(named)
		if namedKorean then return color .. namedKorean .. " (" .. stacks .. " " .. words["stack"] .. ")" end
		-- "Condition: X", "Skill type: Not X" 같은 비고
		local head, rest = body:match("^([%a ]+): (.+)$")
		if head and words[head .. ":"] then
			local neg = rest:match("^Not (.+)$")
			local korean = lookup(neg or rest) or (neg or rest)
			return color .. words[head .. ":"] .. ": " .. korean .. (neg and (" " .. words["Not"]) or "")
		end
		-- 이름 앞에 붙는 대상("enemy Life" 등)은 떼고 찾습니다.
		local function name(text)
			return lookup(text) or (text:match("^%l+ (.+)$") and lookup(text:match("^%l+ (.+)$"))) or text
		end
		-- "+0.9 per 1 Life" → "생명력 1당 +0.9", "per Frenzy Charge" → "격분 충전당"
		local base, per = body:match("^(.-)per (.+)$")
		if per and base:match("^[%d%.%%%+%- ]*$") and (base == "" or base:sub(-1) == " ") then
			local div, perName = per:match("^([%d%.]+) (.+)$")
			base = base:gsub(" +$", "")
			return color .. name(perName or per) .. (div and (" " .. div) or "") .. "당" .. (base ~= "" and (" " .. base) or "")
		end
		-- "+25% of Life Cost" → "생명력 소모의 +25%"
		local ofBase, ofName = body:match("^(.-)%% of (.+)$")
		if ofBase and ofBase:match("^[%+%-]?[%d%.]+[%d%.%%%+%- ]*$") then
			return color .. name(ofName) .. "의 " .. ofBase .. (ofBase:sub(-1) == "%" and "" or "%")
		end
		-- "If Life Unreserved >= 2" → "점유되지 않은 생명력 >= 2일 때"
		local ifName, op, threshold = body:match("^If (.+) ([<>]=) (.+)$")
		if ifName then
			return color .. name(ifName) .. " " .. op .. " " .. name(threshold) .. "일 때"
		end
		-- "3034 to 4551" 같은 범위, "50% to Chaos" 같은 변환
		local low, high = body:match("^(%-?[%d%.,]+) to (%-?[%d%.,]+)$")
		if low then return color .. low .. " ~ " .. high end
		local share, target = body:match("^([%d%.]+%%) to (%a+)$")
		if share then return color .. share .. " → " .. name(target) end
		local slot = body:match("^When in slot #(%d+)$")
		if slot then return color .. slot .. "번 슬롯일 때" end
		local limit = body:match("^Limited to (.+)$")
		if limit then return color .. "최대 " .. name(limit) end
		return part
	end
	if not text:find(", ", 1, true) then return one(text) end
	-- "Attack, Hit"나 "+25% of Life Cost, If X >= Y"처럼 쉼표로 이은 글자는 먼저 하나씩 바꿉니다.
	-- 하나도 안 바뀌면("Armala, the Widow" 같은 이름) 통째로 찾습니다.
	local parts = { }
	for part in (text .. ", "):gmatch("(.-), ") do
		parts[#parts + 1] = one(part)
	end
	local joined = table.concat(parts, ", ")
	if joined ~= text then return joined end
	return one(text)
end

-- 자세히 보기의 계산식 줄: 줄 앞 이름표("Min:", "^8Total:" 등)와 괄호 안 설명("(damage from crits)" 등)만
-- 한글로 바꿉니다. 숫자와 식은 그대로 둡니다.
function gachaKoreanBreakdownLine(line)
	if type(line) ~= "string" then return line end
	-- "8351 to 8351" 같은 범위는 "8351 ~ 8351"로 씁니다.
	line = line:gsub("(%d) to (%-?%d)", "%1 ~ %2")
	if not line:find("%a") then return line end
	gachaKoreanBreakdown("Value")
	local words = gachaKoreanBreakdownWords
	if not words then return line end
	local prefix, label, rest = line:match("^(%^x%x%x%x%x%x%x)(%a[%w '/%-]*):(.*)$")
	if not prefix then prefix, label, rest = line:match("^(%^%d)(%a[%w '/%-]*):(.*)$") end
	if not prefix then prefix, label, rest = "", line:match("^(%a[%w '/%-]*):(.*)$") end
	local korean = label and words["line:" .. label .. ":"]
	if korean then line = prefix .. korean .. ":" .. rest end
	-- 숫자 뒤 이름: "\t29 ^x..Minion Life", "818.5 incoming damage", "x 0.237 damage mult"
	local lead, nameColor, tailName = line:match("^(%s*[x=/%+%-]? ?%-?[%d%.,]+%%?) (%^x%x%x%x%x%x%x)(.+)$")
	if not lead then
		nameColor = ""
		lead, tailName = line:match("^(%s*[x=/%+%-]? ?%-?[%d%.,]+%%?) (%a[%a '%-]*)$")
	end
	if lead and tailName then
		line = lead .. " " .. nameColor .. gachaKoreanBreakdown(tailName)
	end
	local over = line:match("^Crit is overcapped by (.*)$")
	if over then line = "치명타 확률 초과분 " .. over end
	if not line:find("(", 1, true) then return line end
	return (line:gsub("%(([^()]+)%)", function(note)
		local korean = words[note]
		if korean then return "(" .. korean .. ")" end
		-- 숫자가 든 설명("multiplier from 8% chance …")은 숫자를 #으로 바꿔 찾고, 찾은 한글에 숫자를 차례로 되돌려 넣습니다.
		local numbers = { }
		local template = note:gsub("%d[%d,%.]*", function(number)
			local core, tail = number:match("^(.-)([,%.]*)$")
			numbers[#numbers + 1] = core
			return "#" .. tail
		end)
		local found = #numbers > 0 and words["~" .. template]
		if not found then return nil end
		local index = 0
		return "(" .. found:gsub("#", function()
			index = index + 1
			return numbers[index] or "#"
		end) .. ")"
	end))
end

"""

# (원본 글자, 바꿀 글자, 원본에 있어야 하는 횟수)
BREAKDOWN_PATCHES = [
    # 표 칸 폭 계산 (천 단위 쉼표가 있을 때·없을 때 두 곳)
    ('DrawStringWidth(16, "VAR", col.label) + 6, DrawStringWidth(12, "VAR", row[col.key])',
     'DrawStringWidth(16, "VAR", gachaKoreanBreakdown(col.label)) + 6, DrawStringWidth(12, "VAR", gachaKoreanBreakdown(row[col.key]))', 2),
    ('6 + DrawStringWidth(16, "VAR", section.label..":")',
     '6 + DrawStringWidth(16, "VAR", gachaKoreanBreakdown(section.label)..":")', 1),
    # 표 제목·머리글·칸 글자
    ('DrawString(x + 2, y, "LEFT", 16, "VAR", "^7"..section.label..":")',
     'DrawString(x + 2, y, "LEFT", 16, "VAR", "^7"..gachaKoreanBreakdown(section.label)..":")', 1),
    ('DrawString(colX, y + 2, "LEFT", 16, "VAR", col.label)',
     'DrawString(colX, y + 2, "LEFT", 16, "VAR", gachaKoreanBreakdown(col.label))', 1),
    ('"^7"..formatNumSep(tostring(row[col.key]))',
     '"^7"..formatNumSep(tostring(gachaKoreanBreakdown(row[col.key])))', 2),
    ('"^7"..tostring(row[col.key]))',
     '"^7"..tostring(gachaKoreanBreakdown(row[col.key])))', 1),
    # 출처 이름의 아이템 이름
    ('row.sourceName = colorCodes[item.rarity]..item.name',
     'row.sourceName = colorCodes[item.rarity]..gachaKoreanItemName(item)', 1),
    ('row.sourceLabel = colorCodes[row.item.rarity]..row.item.name',
     'row.sourceLabel = colorCodes[row.item.rarity]..gachaKoreanItemName(row.item)', 1),
    # 출처 칸에 마우스를 올렸을 때 툴팁 제목
    ('tooltip:AddLine(16, "Total from "..sourceType..":")',
     'tooltip:AddLine(16, gachaKoreanBreakdown(sourceType).." 합계:")', 1),
    # 계산식 줄 (폭 계산 두 곳, 그리기 한 곳)
    ('DrawStringWidth(section.textSize, "VAR", line)',
     'DrawStringWidth(section.textSize, "VAR", gachaKoreanBreakdownLine(line))', 2),
    ('DrawString(x + 4, lineY, "LEFT", section.textSize, "VAR", formatNumSep(line))',
     'DrawString(x + 4, lineY, "LEFT", section.textSize, "VAR", formatNumSep(gachaKoreanBreakdownLine(line)))', 1),
]

# 계산 탭 칸 글자(오라·버프 목록, 전투 버프, 저주 등): 칸 값을 그릴 때 같은 번역 함수를 거칩니다. 숫자는 그대로 나옵니다.
CALC_CELL_PATCHES = [
    ("Classes/CalcSectionControl.lua",
     '"^7"..formatCalcStr(colData.format, actor, colData)',
     '"^7"..gachaKoreanBreakdown(formatCalcStr(colData.format, actor, colData))'),
]
# 계산 방식 목록(유효 DPS 등): label은 영어로 두고 koreanLabel을 붙입니다.
CALC_MODES = ["Unbuffed", "Buffed", "In Combat", "Effective DPS"]


def patch_breakdown(src: Path) -> None:
    screens = json.loads(KOREAN_SCREENS.read_text(encoding="utf-8"))
    words = screens["breakdown"]
    # 계산식 줄 앞 이름표("Min:")는 표 글자("Condition:")와 겹치지 않게 "line:" 키로 따로 넣습니다.
    line_labels = {f"line:{en}": ko for en, ko in screens["breakdown_lines"].items()}
    # 숫자가 든 괄호 설명은 숫자 자리를 #으로 둔 틀로 찾습니다 ("~" 키).
    line_labels.update({f"~{en}": ko for en, ko in screens["breakdown_numbered"].items()})
    lines = ["-- PoE Tools: 계산 탭 자세히 보기 표의 한글 (tools/pob/korean_screens.json의 breakdown, breakdown_lines)", "return {"]
    lines += [f"\t[{lua_string(en)}] = {lua_string(ko)}," for en, ko in sorted({**words, **line_labels}.items())]
    lines.append("}")
    (src / "Data" / "KoreanBreakdown.lua").write_text("\n".join(lines) + "\n", encoding="utf-8")
    common = src / "Modules" / "Common.lua"
    common.write_text(BREAKDOWN_HELPER + common.read_text(encoding="utf-8"), encoding="utf-8")
    path = src / "Classes" / "CalcBreakdownControl.lua"
    text = path.read_text(encoding="utf-8")
    done, missing = 0, []
    for old, new, count in BREAKDOWN_PATCHES:
        if text.count(old) == count:
            text = text.replace(old, new)
            done += 1
        else:
            missing.append(old[:50])
    path.write_text(text, encoding="utf-8")
    print(f"한글 화면 글자: 계산 탭 자세히 보기 {len(words)}개, 바꾼 곳 {done}/{len(BREAKDOWN_PATCHES)}")
    if missing:
        print(f"경고: CalcBreakdownControl.lua에서 찾지 못해 영어로 둔 곳: {missing}")
    for rel, old, new in CALC_CELL_PATCHES:
        path = src / rel
        text = path.read_text(encoding="utf-8")
        if text.count(old) == 1:
            path.write_text(text.replace(old, new), encoding="utf-8")
            print(f"한글 화면 글자: 계산 탭 칸 글자 ({rel})")
        else:
            print(f"경고: {rel}에서 칸 글자 자리를 찾지 못해 영어로 둡니다.")
    path = src / "Classes" / "CalcsTab.lua"
    text = path.read_text(encoding="utf-8")
    modes = 0
    for en in CALC_MODES:
        pattern = re.compile(r'(label = ' + re.escape(lua_string(en)) + r')(\s*,\s*buffMode)')
        text, n = pattern.subn(lambda m: f"{m.group(1)}, koreanLabel = {lua_string(words[en])}{m.group(2)}", text)
        modes += n
    path.write_text(text, encoding="utf-8")
    print(f"한글 화면 글자: 계산 방식 목록 {modes}/{len(CALC_MODES)}")


def cluster_names(korean_stats: Path) -> dict[str, str]:
    text = korean_stats.read_text(encoding="utf-8")
    names = {}
    for en, ko in re.findall(r'\["# Added Passive Skill is ([^"]+)","([^"]+)"', text):
        ko_name = re.sub(r"\s*패시브 스킬 \S+ 추가$", "", ko)
        if ko_name and ko_name != ko:
            names[en] = ko_name
    return names


# 아이템 툴팁 아래쪽 클러스터 주얼 패시브(이름과 효과 줄)에 한글 줄을 붙입니다. 두 곳(특화 패시브·핵심 패시브)입니다.
CLUSTER_HELPER = """-- PoE Tools: 클러스터 주얼 패시브의 한글 이름·효과 줄 (tools/pob/korean_tooltips.py)
function gachaKoreanClusterName(tooltip, name, fontSize)
	if gachaKoreanPassives == nil then
		local ok, list = pcall(LoadModule, "Data/KoreanPassives")
		gachaKoreanPassives = ok and type(list) == "table" and list or false
	end
	local korean = gachaKoreanPassives and gachaKoreanPassives[name]
	if korean then
		tooltip:AddLine(fontSize - 2, "^xBFB39C" .. korean.name, "FONTIN SC")
	end
end

function gachaKoreanClusterStat(tooltip, line, fontSize)
	if gachaKoreanModLine == nil then
		local ok, translate = pcall(LoadModule, "Data/KoreanMods")
		gachaKoreanModLine = ok and type(translate) == "function" and translate or false
	end
	local korean = gachaKoreanModLine and gachaKoreanModLine(line)
	if korean then
		tooltip:AddLine(fontSize - 2, "^xBFB39C" .. korean, "FONTIN SC")
	end
end

"""

CLUSTER_PATCHES = [
    ('tooltip:AddLine(fontSizeBig, colorCodes.MAGIC .. node.dn, "FONTIN SC")',
     'tooltip:AddLine(fontSizeBig, colorCodes.MAGIC .. node.dn, "FONTIN SC") gachaKoreanClusterName(tooltip, node.dn, fontSizeBig)'),
    ('tooltip:AddLine(fontSizeBig, "^x7F7F7F"..stat, "FONTIN SC")',
     'tooltip:AddLine(fontSizeBig, "^x7F7F7F"..stat, "FONTIN SC") gachaKoreanClusterStat(tooltip, stat, fontSizeBig)'),
]


def patch_cluster_tooltip(src: Path) -> None:
    common = src / "Modules" / "Common.lua"
    common.write_text(CLUSTER_HELPER + common.read_text(encoding="utf-8"), encoding="utf-8")
    path = src / "Classes" / "ItemsTab.lua"
    text = path.read_text(encoding="utf-8")
    done = 0
    for old, new in CLUSTER_PATCHES:
        if text.count(old) == 2:
            text = text.replace(old, new)
            done += 2
    path.write_text(text, encoding="utf-8")
    print(f"한글 툴팁: 클러스터 주얼 패시브 ({done}/4곳)")


# 설정 탭의 판테온·지도 옵션 툴팁: 옵션 줄은 게임 번역(KoreanMods)으로, 이름은 자세히 보기 표의 한글로 바꿉니다.
CONFIG_HELPER = """-- PoE Tools: 설정 탭 툴팁의 옵션 줄 한글 (tools/pob/korean_tooltips.py). 번역이 없으면 영어 그대로 둡니다.
local function gachaKoreanConfigLine(line)
	if gachaKoreanModLine == nil then
		local ok, translate = pcall(LoadModule, "Data/KoreanMods")
		gachaKoreanModLine = ok and type(translate) == "function" and translate or false
	end
	return gachaKoreanModLine and gachaKoreanModLine(line) or line
end

"""

# (원본 글자, 바꿀 글자, 원본에 있어야 하는 횟수)
CONFIG_PATCHES = [
    # 판테온: 영혼 이름과 옵션 줄
    ("tooltip:AddLine(20, '^8'..name)", "tooltip:AddLine(20, '^8'..gachaKoreanBreakdown(name))", 1),
    ("table.insert(lines, mod.line)", "table.insert(lines, gachaKoreanConfigLine(mod.line))", 1),
    # 지도 옵션: 옵션 줄과 등급 이름
    ("tooltip:AddLine(14, '^7'..line)", "tooltip:AddLine(14, '^7'..gachaKoreanConfigLine(line))", 1),
    ("tooltip:AddLine(14, '   ^7'..line)", "tooltip:AddLine(14, '   ^7'..gachaKoreanConfigLine(line))", 2),
    ("tooltip:AddLine(14, '   ^7'..s_format(line, modValue))", "tooltip:AddLine(14, '   ^7'..gachaKoreanConfigLine(s_format(line, modValue)))", 1),
    ("tooltip:AddLine(14, '   ^7'..s_format(line, modValue[1], modValue[2]))",
     "tooltip:AddLine(14, '   ^7'..gachaKoreanConfigLine(s_format(line, modValue[1], modValue[2])))", 1),
    ('for i, tier in ipairs({"Low", "Med", "High"}) do', 'for i, tier in ipairs({"하급", "중급", "상급"}) do', 2),
]

# 지도 옵션 목록(Data/ModMap.lua의 Prefix·Suffix) 항목의 한글 이름. label은 검색에 쓰여서 두고 koreanLabel을 붙입니다.
MAP_MOD_LABELS = {
    "Armoured": "적 물리 피해 감소",
    "Hexproof": "적 저주 면역",
    "Hexwarded": "적에게 거는 저주 효과 감소",
    "Resistant": "적 원소·카오스 저항",
    "Unstoppable": "적 감속 불가",
    "Impervious": "적 중독·출혈 회피",
    "Savage": "적 피해 증가",
    "Burning": "적 물리 피해 일부를 화염 피해로 추가",
    "Freezing": "적 물리 피해 일부를 냉기 피해로 추가",
    "Shocking": "적 물리 피해 일부를 번개 피해로 추가",
    "Profane": "적 물리 피해 일부를 카오스 피해로 추가·위축",
    "Fleet": "적 이동·공격·시전 속도 증가",
    "Impaling": "적 공격 시 꿰뚫기",
    "Conflagrating": "적 타격 시 항상 점화",
    "Empowered": "적 타격 시 원소 상태 이상",
    "Overlord's": "보스 피해·공격·시전 속도 증가",
    "of Congealment": "생명력·마나 흡수 불가",
    "of Drought": "플라스크 충전 획득 감소",
    "of Exposure": "최대 저항 감소",
    "of Impotence": "효과 범위 감소",
    "of Insulation": "적 원소 상태 이상 회피",
    "of Miring": "적 정확도 증가·주문 피해 억제 감소",
    "of Rust": "막기 확률·방어도 감소",
    "of Smothering": "생명력·에너지 보호막 회복 속도 감소",
    "of Stasis": "생명력·마나·에너지 보호막 재생 불가",
    "of Toughness": "적이 받는 추가 치명타 피해 감소",
    "of Fatigue": "재사용 대기시간 회복 속도 감소",
    "of Doubt": "오라 효과 감소",
    "of Imprecision": "정확도 감소",
    "of Venom": "적 타격 시 중독",
    "of Deadliness": "적 치명타 확률·배율 증가",
}


def patch_config_tooltips(src: Path) -> None:
    path = src / "Modules" / "ConfigOptions.lua"
    if not path.exists() or not (src / "Data" / "ModMap.lua").exists():
        # PoE 2 PoB처럼 판테온·지도 옵션 파일이 다르면 건너뜁니다.
        print("한글 화면 글자: 설정 탭 판테온·지도 옵션 파일이 없어 건너뜁니다.")
        return
    text = path.read_text(encoding="utf-8")
    done, missing = 0, []
    for old, new, count in CONFIG_PATCHES:
        if text.count(old) == count:
            text = text.replace(old, new)
            done += 1
        else:
            missing.append(old[:40])
    path.write_text(CONFIG_HELPER + text, encoding="utf-8")
    path = src / "Data" / "ModMap.lua"
    text = path.read_text(encoding="utf-8")
    labels = 0
    for val, ko in MAP_MOD_LABELS.items():
        pattern = re.compile(r'(\{ val = ' + re.escape(lua_string(val)) + r',)')
        text, n = pattern.subn(lambda m: f"{m.group(1)} koreanLabel = {lua_string(ko)},", text)
        labels += n
    path.write_text(text, encoding="utf-8")
    print(f"한글 화면 글자: 설정 탭 판테온·지도 옵션 툴팁 {done}/{len(CONFIG_PATCHES)}, 지도 옵션 목록 {labels}/{len(MAP_MOD_LABELS)}")
    if missing:
        print(f"경고: ConfigOptions.lua에서 찾지 못해 영어로 둔 곳: {missing}")
    patch_config_tips(src)


# 설정 탭 옵션 설명 툴팁(ConfigOptions.lua의 tooltip). 영어 설명 전체를 키로 한글 설명을 찾습니다.
# 숫자가 바뀌는 설명("~" 키)은 숫자 자리를 #으로 둔 틀로 찾습니다. 색 코드(^7, ^xE05030)의 숫자는 그대로 둡니다.
CONFIG_TIP_HELPER = r"""-- PoE Tools: 설정 탭 옵션 설명의 한글 (tools/pob/korean_tooltips.py). 번역이 없으면 영어 그대로 둡니다.
function gachaKoreanConfigTip(text)
	if type(text) ~= "string" then return text end
	if gachaKoreanConfigTips == nil then
		local ok, tips = pcall(LoadModule, "Data/KoreanConfigTips")
		gachaKoreanConfigTips = ok and type(tips) == "table" and tips or false
	end
	local tips = gachaKoreanConfigTips
	if not tips then return text end
	if tips[text] then return tips[text] end
	local numbers = { }
	local template = (" " .. text):gsub("([^%^%w])(%d+%.?%d*)", function(before, number)
		numbers[#numbers + 1] = number
		return before .. "#"
	end):sub(2)
	local found = #numbers > 0 and tips["~" .. template]
	if not found then return text end
	local index = 0
	return (found:gsub("#", function()
		index = index + 1
		return numbers[index] or "#"
	end))
end

"""

CONFIG_TAB_PATCHES = [
    ("t_insert(tooltipFuncs, varData.tooltip)",
     "t_insert(tooltipFuncs, type(varData.tooltip) == \"function\" and function(...) return gachaKoreanConfigTip(varData.tooltip(...)) end or gachaKoreanConfigTip(varData.tooltip))"),
    ("return \"This option is specific to '\"..self.build.spec.nodes[ifOption].dn..\"'.\"",
     "return \"'\"..gachaKoreanBreakdown(self.build.spec.nodes[ifOption].dn)..\"' 전용 옵션입니다.\""),
    ('colorCodes.NEGATIVE.."This config option is conditional with missing source and is invalid."',
     'colorCodes.NEGATIVE.."이 설정 옵션은 조건의 출처가 없어 적용되지 않습니다."'),
]


def config_tip_key(english: str) -> str:
    # Lua의 gachaKoreanConfigTip과 같은 규칙: ^나 글자·숫자 뒤가 아닌 숫자를 #으로 바꿉니다.
    return re.sub(r"(?<=[^\^A-Za-z0-9])(\d+\.?\d*)", "#", " " + english)[1:]


def patch_config_tips(src: Path) -> None:
    tips = json.loads(KOREAN_SCREENS.read_text(encoding="utf-8"))["config_tips"]
    path = src / "Classes" / "ConfigTab.lua"
    if not path.exists():
        return
    lines = ["-- PoE Tools: 설정 탭 옵션 설명의 한글 (tools/pob/korean_screens.json의 config_tips)", "return {"]
    for en, ko in sorted(tips.items()):
        key = "~" + config_tip_key(en[1:]) if en.startswith("~") else en
        lines.append(f"\t[{lua_string(key)}] = {lua_string(ko)},")
    lines.append("}")
    (src / "Data" / "KoreanConfigTips.lua").write_text("\n".join(lines) + "\n", encoding="utf-8")
    text = path.read_text(encoding="utf-8")
    done, missing = 0, []
    for old, new in CONFIG_TAB_PATCHES:
        if text.count(old) == 1:
            text = text.replace(old, new)
            done += 1
        else:
            missing.append(old[:40])
    path.write_text(CONFIG_TIP_HELPER + text, encoding="utf-8")
    print(f"한글 화면 글자: 설정 탭 옵션 설명 {len(tips)}개, 바꾼 곳 {done}/{len(CONFIG_TAB_PATCHES)}")
    if missing:
        print(f"경고: ConfigTab.lua에서 찾지 못해 영어로 둔 곳: {missing}")


def patch_affix_dropdown(src: Path) -> None:
    if not patch(src / "Classes" / "ItemsTab.lua", AFFIX_ANCHOR, AFFIX_BLOCK, "제작 옵션 목록 한글"):
        return
    path = src / "Classes" / "DropDownControl.lua"
    text = path.read_text(encoding="utf-8")
    missing = []
    for old, new in DROPDOWN_PATCHES:
        if text.count(old) == 1:
            text = text.replace(old, new)
        else:
            missing.append(old.strip()[:40])
    path.write_text(text, encoding="utf-8")
    print(f"한글 화면 글자: 제작 옵션 목록 ({len(DROPDOWN_PATCHES) - len(missing)}곳)")
    if missing:
        print(f"경고: DropDownControl.lua에서 찾지 못해 영어로 둔 곳: {missing}")


# 아이템 목록 검색칸을 만든 바로 뒤. 이 칸을 누를 때만 한글 입력 창이 자동으로 뜨게 표시합니다 (EDIT_PATCHES 참고).
SEARCH_FLAG_ANCHOR = "\tend, nil, nil, true)\n\tself.controls.searchMode = "
SEARCH_FLAG = ("\tend, nil, nil, true)\n"
               "\t-- PoE Tools: 이 칸을 누르면 한글 입력 창을 자동으로 엽니다 (tools/pob/korean_tooltips.py)\n"
               "\tself.controls.search.koreanInput = true\n"
               "\tself.controls.searchMode = ")

# 입력칸(EditControl.lua): 한글(UTF-8 여러 바이트)을 한 글자로 지우고, 붙여넣은 한글을 "?"로 바꾸지 않습니다.
# 커서 이동(←→)은 PoB가 이미 글자 단위로 처리합니다.
CONTINUATION = "(function(b) return b and b >= 128 and b < 192 end)"
# pob-run.ts의 EDIT_CLICK_SIGNAL과 같아야 합니다.
EDIT_CLICK_SIGNAL = "poe-tools:edit-click"
EDIT_PATCHES = [
    # Backspace: 앞 글자가 여러 바이트면 그 글자 전체를 지웁니다.
    ("\t\t\tself.buf = self.buf:sub(1, self.caret - 1 - len) .. self.buf:sub(self.caret)\n",
     "\t\t\t-- PoE Tools: 한글 등 여러 바이트 글자는 한 글자 전체를 지웁니다.\n"
     f"\t\t\twhile self.caret - len > 1 and {CONTINUATION}(self.buf:byte(self.caret - len)) do\n"
     "\t\t\t\tlen = len + 1\n"
     "\t\t\tend\n"
     "\t\t\tself.buf = self.buf:sub(1, self.caret - 1 - len) .. self.buf:sub(self.caret)\n"),
    # Delete: 커서 뒤 글자가 여러 바이트면 그 글자 전체를 지웁니다.
    ("\t\t\tself.buf = self.buf:sub(1, self.caret - 1) .. self.buf:sub(self.caret + len)\n",
     "\t\t\t-- PoE Tools: 한글 등 여러 바이트 글자는 한 글자 전체를 지웁니다.\n"
     f"\t\t\twhile self.caret + len <= #self.buf and {CONTINUATION}(self.buf:byte(self.caret + len)) do\n"
     "\t\t\t\tlen = len + 1\n"
     "\t\t\tend\n"
     "\t\t\tself.buf = self.buf:sub(1, self.caret - 1) .. self.buf:sub(self.caret + len)\n"),
    # 입력칸을 마우스로 누르면 페이지에 알립니다. pob-run.ts가 이 신호(창 제목으로 전달)를 받아 한글 입력 창을 엽니다.
    ('\tif key == "LEFTBUTTON" then\n\t\tif not self.Object:IsMouseOver() then\n\t\t\treturn\n\t\tend\n',
     '\tif key == "LEFTBUTTON" then\n\t\tif not self.Object:IsMouseOver() then\n\t\t\treturn\n\t\tend\n'
     "\t\t-- PoE Tools: 입력칸을 눌렀다고 페이지에 알립니다 (한글 입력 창을 엽니다).\n"
     "\t\t-- 한글 검색을 넣은 칸(koreanInput, 아래 SEARCH_FLAG)만 알립니다. 다른 칸은 오른쪽 아래 버튼으로 엽니다.\n"
     f'\t\tif SetWindowTitle and self.koreanInput then SetWindowTitle("{EDIT_CLICK_SIGNAL}") end\n'),
    # 붙여넣기: 영어가 아닌 글자를 "?"로 바꾸지 않습니다.
    ('\t\t\ttext = text:gsub("[\\128-\\255]","?")\n',
     "\t\t\t-- PoE Tools: 한글을 붙여넣을 수 있게 \"?\"로 바꾸지 않습니다.\n"),
]


def patch_edit_control(src: Path) -> None:
    path = src / "Classes" / "EditControl.lua"
    text = path.read_text(encoding="utf-8")
    missing = []
    for old, new in EDIT_PATCHES:
        if text.count(old) == 1:
            text = text.replace(old, new)
        else:
            missing.append(old.strip()[:40])
    path.write_text(text, encoding="utf-8")
    print(f"한글 입력: 입력칸 {len(EDIT_PATCHES) - len(missing)}곳")
    if missing:
        print(f"경고: EditControl.lua에서 찾지 못해 건너뛴 곳: {missing}")


# KoreanMods.lua의 번역 함수. 숫자 규칙은 tools/crawl_korean_stats.py의 NUMBER와 같아야 합니다.
MODS_FUNCTION = """
-- 숫자와 "(30-40)" 같은 범위를 앞에서부터 차례로 "#"로 바꾸고, 바뀐 값들을 모읍니다.
local function tokenize(line)
	local tokens, parts, pos = { }, { }, 1
	while true do
		local rangeStart, rangeEnd = line:find("%+?%(%-?%d+%.?%d*%-%-?%d+%.?%d*%)", pos)
		local numberStart, numberEnd = line:find("[%+%-]?%d+%.?%d*", pos)
		if not rangeStart and not numberStart then
			break
		end
		local first, last = numberStart, numberEnd
		if rangeStart and (not numberStart or rangeStart <= numberStart) then
			first, last = rangeStart, rangeEnd
		end
		parts[#parts + 1] = line:sub(pos, first - 1)
		parts[#parts + 1] = "#"
		tokens[#tokens + 1] = line:sub(first, last)
		pos = last + 1
	end
	parts[#parts + 1] = line:sub(pos)
	return table.concat(parts), tokens
end

local function translate(line)
	line = line:gsub("%^x%x%x%x%x%x%x", ""):gsub("%^%d", "")
	local key, tokens = tokenize(line)
	local row = rows[key]
	-- PoB는 보조 젬 이름 끝에 " Support"를 붙여 적기도 합니다.
	if not row and key:sub(-8) == " Support" then
		row = rows[key:sub(1, -9)]
	end
	if not row then
		return nil
	end
	local korean = row[1]
	for i = 2, #row, 3 do
		local value = tokens[row[i + 1] + 1] or "#"
		if row[i + 2] == 1 then
			if not value:match("^[%+%-]") then value = "+" .. value end
		elseif row[i + 2] == 2 then
			-- PoE 2 데이터(tools/crawl_poe2_korean.py)는 한글 틀에 부호가 없어서 PoB 줄의 부호를 그대로 씁니다.
		else
			value = value:gsub("^%+", "")
		end
		korean = korean:gsub("{" .. row[i] .. "}", (value:gsub("%%", "%%%%")))
	end
	return korean
end

return translate
"""


def write_korean_mods(src: Path, korean_stats: Path) -> int:
    rows = json.loads(korean_stats.read_text(encoding="utf-8"))
    # 젬 효과 줄(tools/korean_gems.json)도 같은 표로 번역합니다. 아이템 옵션 틀과 겹치면 아이템 쪽을 씁니다.
    korean_gems = korean_stats.with_name("korean_gems.json")
    if korean_gems.exists():
        keys = {row[0] for row in rows}
        rows += [row for row in json.loads(korean_gems.read_text(encoding="utf-8"))["stats"] if row[0] not in keys]
    lines = ["-- PoE Tools: 아이템 옵션 줄의 한글 (tools/pob/korean_tooltips.py가 RePoE 데이터로 만듦)", "local rows = {}"]
    # 한 함수에 상수가 너무 많아지지 않게 2000줄씩 나눠 채웁니다.
    for start in range(0, len(rows), 2000):
        lines.append("do")
        for key, korean, slots in rows[start:start + 2000]:
            flat = "".join(f", {n}, {pos}, {plus}" for n, pos, plus in slots)
            lines.append(f"\trows[{lua_string(key)}] = {{ {lua_string(korean)}{flat} }}")
        lines.append("end")
    (src / "Data" / "KoreanMods.lua").write_text("\n".join(lines) + "\n" + MODS_FUNCTION, encoding="utf-8")
    return len(rows)


# PoE 2 PoB(PathOfBuilding-PoE2)에서 모양이 다른 자리: PoE 1 자리 → [(PoE 2 자리, 넣을 코드)]. patch()가 차례로 찾습니다.
POE2_ANCHORS = {
    # 노드 효과 줄에 인자(localIncEffect)가 하나 더 있습니다.
    ANCHOR: [("""		for i, line in ipairs(mNode.sd) do
			addModInfoToTooltip(mNode, i, line, localIncEffect)
		end
""", KOREAN_BLOCK)],
    # 옵션 줄에 배경색 인자(bg)가 붙고 한 단계 덜 들여 씁니다.
    ITEM_ANCHOR: [("""					for _ = 1, variantCount do
						tooltip:AddLine(fontSizeBig, formattedModLine, "FONTIN SC", bg)
					end
""", ITEM_BLOCK), ("""					for _ = 1, variantCount do
						tooltip:AddLine(fontSizeBig, formattedModLine, "FONTIN SC", bg, modLine)
					end
""", ITEM_BLOCK)],  # PoB-PoE2 v0.25.0
    NAME_ANCHOR: [(NAME_ANCHOR.replace('gsub(" %(.+%)",""),"FONTIN SC")', 'gsub(" %(.+%)",""), "FONTIN SC")'), NAME_BLOCK)],
    # 젬 툴팁 제목이 스킬 이름이 아니라 젬 이름(gemData.name)이고 아이콘 자리만큼 들여 씁니다.
    GEM_ANCHOR: [("""		tooltip:AddLine(fontSizeTitle, colorCodes.GEM .. iconNameIndent .. gemInstance.gemData.name, "FONTIN SC")
	end
""", """	-- PoE Tools: 젬 한글 이름 (tools/pob/korean_tooltips.py)
	if gachaKoreanItemNames == nil then
		local ok, names = pcall(LoadModule, "Data/KoreanItems")
		gachaKoreanItemNames = ok and type(names) == "table" and names or false
	end
	local koreanGemName = gachaKoreanItemNames and (gachaKoreanItemNames[gemInstance.gemData.name] or gachaKoreanItemNames[grantedEffect.name])
	if koreanGemName then
		tooltip:AddLine(fontSizeBig, "^xBFB39C" .. iconNameIndent .. koreanGemName, "FONTIN SC")
	end
""")],
    # 옵션 묶음 반복문이 if/else 안에 있어서 한 단계 더 들여 쓰고, gsub 인자 사이에 공백이 없습니다.
    AFFIX_ANCHOR: [("""			if #lastSeries.modList == 2 then
				lastSeries.label = lastSeries.label:gsub("%(%-?[%d%.]+%-%-?[%d%.]+%)","#"):gsub("%-?%d+%.?%d*","#")
				lastSeries.haveRange = true
			end
		end
	end
""", AFFIX_BLOCK)],
}


def patch(path: Path, anchor: str, block: str, label: str) -> bool:
    """anchor 바로 뒤에 block을 넣습니다. PoE 2 PoB에서 모양이 다른 자리는 POE2_ANCHORS의 (자리, 넣을 코드)도 찾아봅니다."""
    text = path.read_text(encoding="utf-8")
    for candidate, code in [(anchor, block), *POE2_ANCHORS.get(anchor, [])]:
        candidate = spaced_replacement(text, candidate, "")[0]
        if candidate in text:
            path.write_text(text.replace(candidate, candidate + code, 1), encoding="utf-8")
            return True
    print(f"경고: {path.name}에서 {label}을 넣을 자리를 찾지 못해 건너뜁니다 (PoB는 영어로 동작).")
    return False


# 3) 화면 글자: 왼쪽 능력치 목록 이름과 위쪽 탭 버튼 (tools/pob/korean_ui.json)
KOREAN_UI = Path(__file__).resolve().parent / "korean_ui.json"

# 능력치 이름은 계산 코드에서도 비교에 쓰이므로(예: "Unreserved Life") 표는 그대로 두고, 그릴 때만 한글로 바꿉니다.
LABEL_HELPER = """-- PoE Tools: 능력치 이름을 그릴 때만 한글로 바꿉니다 (tools/pob/korean_tooltips.py)
function gachaKoreanLabel(label)
	if gachaKoreanLabels == nil then
		local ok, labels = pcall(LoadModule, "Data/KoreanUI")
		gachaKoreanLabels = ok and type(labels) == "table" and labels or false
	end
	return label and gachaKoreanLabels and gachaKoreanLabels[label] or label
end

-- 계산·설정 탭 글자용: 색 코드(^x……, ^숫자)를 빼고 찾고, 앞에 붙은 색 코드는 살려 둡니다.
function gachaKoreanText(label)
	if type(label) ~= "string" then
		return label
	end
	local korean = gachaKoreanLabel(label)
	if korean ~= label or not gachaKoreanLabels then
		return korean
	end
	local plain = label:gsub("%^x%x%x%x%x%x%x", "")
	plain = plain:gsub("%^%d", "")
	plain = plain:match("^%s*(.-)%s*$")
	korean = gachaKoreanLabels[plain]
	if not korean then
		return label
	end
	return (label:match("^%^x%x%x%x%x%x%x") or label:match("^%^%d") or "") .. korean
end

"""

# 계산 탭·설정 탭 (tools/pob/korean_screens.json). 표에 영어 원래 값은 그대로 두고 그릴 때만 바꿉니다.
KOREAN_SCREENS = Path(__file__).resolve().parent / "korean_screens.json"

SCREEN_PATCHES = [
    # 계산 탭 칸 제목과 줄 이름 (CalcsTab.lua의 위쪽 칸도 같은 컨트롤로 그립니다)
    ("Classes/CalcSectionControl.lua",
     '"VAR BOLD", "^8"..(subSec.label or ""))',
     '"VAR BOLD", "^8"..gachaKoreanText(subSec.label or ""))'),
    ("Classes/CalcSectionControl.lua",
     '"VAR BOLD", textColor..(subSec.label or "")..":")',
     '"VAR BOLD", textColor..gachaKoreanText(subSec.label or "")..":")'),
    ("Classes/CalcSectionControl.lua",
     'DrawStringWidth(16, "VAR BOLD", subSec.label)',
     'DrawStringWidth(16, "VAR BOLD", gachaKoreanText(subSec.label))'),
    ("Classes/CalcSectionControl.lua",
     '"RIGHT_X", 16, "VAR", textColor..rowData.label.."^7:")',
     '"RIGHT_X", 16, "VAR", textColor..gachaKoreanText(rowData.label).."^7:")'),
    ("Classes/CalcSectionControl.lua",
     '"RIGHT_X", 16, "VAR", "^7"..rowData.label.."^7:")',
     '"RIGHT_X", 16, "VAR", "^7"..gachaKoreanText(rowData.label).."^7:")'),
    # 계산 탭 검색: 영어나 한글 어느 쪽으로도 찾습니다.
    ("Classes/CalcsTab.lua",
     "return string.len(searchStr) > 0 and txt:lower():find(searchStr)",
     "return string.len(searchStr) > 0 and (txt:lower():find(searchStr) or gachaKoreanText(txt):lower():find(searchStr, 1, true))"),
    # 설정 탭 묶음 제목
    ("Classes/ConfigTab.lua",
     '{0, 0, 360, 0}, varData.section)',
     '{0, 0, 360, 0}, gachaKoreanText(varData.section))'),
    # 설정 탭 체크 칸 글자
    ("Classes/ConfigTab.lua",
     '{234, 0, 18}, varData.label, function(state)',
     '{234, 0, 18}, gachaKoreanText(varData.label), function(state)'),
    # 설정 탭 입력칸·목록 왼쪽 글자 (길면 글씨를 줄이는 계산도 한글 기준)
    ("Classes/ConfigTab.lua",
     'DrawStringWidth(14, "VAR", varData.label) > 228 and 12 or 14}, "^7"..varData.label)',
     'DrawStringWidth(14, "VAR", gachaKoreanText(varData.label)) > 228 and 12 or 14}, "^7"..gachaKoreanText(varData.label))'),
    # 설정 탭 검색: 영어나 한글 어느 쪽으로도 찾습니다.
    ("Classes/ConfigTab.lua",
     'local label = StripEscapes(varData.label or ""):lower()',
     'local label = StripEscapes(varData.label or ""):lower() .. "\\n" .. StripEscapes(gachaKoreanText(varData.label or "")):lower()'),
    # 설정 탭 목록(DropDown)의 항목: koreanLabel을 달면 DropDownControl.lua 패치가 한글로 그립니다.
    ("Classes/ConfigTab.lua",
     '\t\t\tlocal control\n\t\t\tif varData.type == "check" then\n',
     '\t\t\tlocal control\n'
     '\t\t\t-- PoE Tools: 목록 항목의 한글 이름 (tools/pob/korean_tooltips.py)\n'
     '\t\t\tif type(varData.list) == "table" then\n'
     '\t\t\t\tfor _, entry in ipairs(varData.list) do\n'
     '\t\t\t\t\tif type(entry) == "table" and type(entry.label) == "string" and not entry.koreanLabel then\n'
     '\t\t\t\t\t\tlocal korean = gachaKoreanText(entry.label)\n'
     '\t\t\t\t\t\tif korean ~= entry.label then entry.koreanLabel = korean end\n'
     '\t\t\t\t\tend\n'
     '\t\t\t\tend\n'
     '\t\t\tend\n'
     '\t\t\tif varData.type == "check" then\n'),
]

# 비교 탭: 하위 탭·능력치·계산·설정·슬롯 이름을 그릴 때만 한글로 바꿉니다.
# (원본 글자는 컨트롤 이름·분류 비교·슬롯 찾기에 쓰여서 그대로 둡니다. 같은 줄이 여러 번 있으면 모두 바꿉니다.)
COMPARE_PATCHES = [
    ("Classes/CompareTab.lua",
     '{i == 1 and 0 or 4, 0, 72, 20}, tabName, function()',
     '{i == 1 and 0 or 4, 0, 72, 20}, gachaKoreanText(tabName), function()'),
    ("Classes/CompareTab.lua",
     'labelColor .. (statData.label or statData.stat))',
     'labelColor .. gachaKoreanLabel(statData.label or statData.stat))'),
    ("Classes/CompareTab.lua",
     'labelColor .. statData.label)',
     'labelColor .. gachaKoreanLabel(statData.label))'),
    ("Classes/CompareTab.lua",
     '"^7" .. subSec.label .. ":")',
     '"^7" .. gachaKoreanText(subSec.label) .. ":")'),
    ("Classes/CompareTab.lua",
     'DrawStringWidth(16, "VAR BOLD", subSec.label .. ":")',
     'DrawStringWidth(16, "VAR BOLD", gachaKoreanText(subSec.label) .. ":")'),
    ("Classes/CompareTab.lua",
     'textColor .. rowData.label .. "^7:")',
     'textColor .. gachaKoreanText(rowData.label) .. "^7:")'),
    ("Classes/CompareTab.lua",
     'local labelStr = varData.label or varData.var',
     'local labelStr = gachaKoreanText(varData.label or varData.var)'),
    ("Classes/CompareTab.lua",
     'local labelText = sec.name',
     'local labelText = gachaKoreanText(sec.name)'),
    ("Classes/CompareTab.lua",
     'local displayName = varData.label or varData.var',
     'local displayName = gachaKoreanText(varData.label or varData.var)'),
    ("Classes/CompareTab.lua",
     'return item.label or tostring(val)',
     'return gachaKoreanText(item.label) or tostring(val)'),
    ("Classes/CompareTab.lua",
     '"^7" .. label .. ":" .. (pWarn or "")',
     '"^7" .. gachaKoreanText(label) .. ":" .. (pWarn or "")'),
    ("Classes/CompareTab.lua",
     'tradeHelpers.drawCompactSlotRow(drawY, label,',
     'tradeHelpers.drawCompactSlotRow(drawY, gachaKoreanText(label),'),
    ("Classes/CompareTab.lua",
     '"^7" .. sn .. ":")',
     '"^7" .. gachaKoreanText(sn) .. ":")'),
    ("Classes/CompareTab.lua",
     'DrawString(x, cy + 2, "LEFT", 14, "VAR", "^7" .. label .. ":")',
     'DrawString(x, cy + 2, "LEFT", 14, "VAR", "^7" .. gachaKoreanText(label) .. ":")'),
    ("Classes/ComparePowerReportListControl.lua",
     'return (entry.categoryColor or "^7") .. entry.category',
     'return (entry.categoryColor or "^7") .. gachaKoreanText(entry.category)'),
]


def patch_compare(src: Path) -> None:
    done, missing = 0, []
    for rel, old, new in COMPARE_PATCHES:
        path = src / rel
        text = path.read_text(encoding="utf-8")
        old, new = spaced_replacement(text, old, new)
        n = text.count(old)
        if n:
            path.write_text(text.replace(old, new), encoding="utf-8")
            done += n
        else:
            missing.append(f"{rel}: {old.strip()[:50]}")
    print(f"한글 화면 글자: 비교 탭 바꾼 곳 {done}곳")
    if missing:
        print(f"경고: 비교 탭에서 찾지 못해 영어로 둔 곳: {missing}")


def patch_screens(src: Path) -> None:
    screens = json.loads(KOREAN_SCREENS.read_text(encoding="utf-8"))
    done, missing = 0, []
    for rel, old, new in SCREEN_PATCHES:
        path = src / rel
        text = path.read_text(encoding="utf-8")
        old, new = poe2_replacement(text, old, new)
        if text.count(old) == 1:
            path.write_text(text.replace(old, new), encoding="utf-8")
            done += 1
        else:
            missing.append(f"{rel}: {old.strip()[:50]}")
    # 계산 탭 칸 머리글("Physical:" 같은 고정 글자)은 계산에 쓰이지 않아서 원본 글자를 바로 바꿉니다.
    sections = src / "Modules" / "CalcSections.lua"
    text = sections.read_text(encoding="utf-8")
    headers = 0
    for en, ko in screens["calcs"].items():
        pattern = re.compile(r'(format = (?:colorCodes\.\w+\.\.)?)"' + re.escape(en) + '"')
        text, n = pattern.subn(lambda m: m.group(1) + lua_string(ko), text)
        headers += n
    sections.write_text(text, encoding="utf-8")
    print(f"한글 화면 글자: 계산 탭 {len(screens['calcs'])}개·설정 탭 {len(screens['config'])}개, 바꾼 곳 {done}곳, 칸 머리글 {headers}곳")
    if missing:
        print(f"경고: 찾지 못해 영어로 둔 곳: {missing}")
    patch_import(src, screens["import"])
    patch_skills(src, screens)
    patch_compare(src)
    # 패시브 트리·아이템 비교 툴팁의 안내 문구("이 노드를 빼면:" 같은 화면 전용 글자)
    for rel, texts in screens["tooltips"].items():
        patch_literals(src / rel, texts, f"툴팁({rel.split('/')[-1]})")


def patch_import(src: Path, texts: dict[str, str]) -> None:
    # 가져오기 탭은 따옴표 안 글자가 화면에만 쓰이고 비교·저장에 쓰이지 않아서 원본 글자를 바로 바꿉니다.
    # (새 빌드 이름 "Imported build"처럼 저장되는 글자는 표에 넣지 않습니다.)
    patch_literals(src / "Classes" / "ImportTab.lua", texts, "가져오기 탭")


def patch_literals(path: Path, texts: dict[str, str], title: str) -> None:
    # 따옴표 안 원본 글자("…")를 통째로 한글 글자로 바꿉니다. 화면에만 쓰이는 글자만 표에 넣습니다.
    text = path.read_text(encoding="utf-8")
    done, missing = 0, []
    for en, ko in texts.items():
        n = text.count(lua_string(en))
        if n:
            text = text.replace(lua_string(en), lua_string(ko))
            done += n
        else:
            missing.append(en)
    path.write_text(text, encoding="utf-8")
    print(f"한글 화면 글자: {title} {len(texts) - len(missing)}개, 바꾼 곳 {done}곳")
    if missing:
        print(f"경고: {title}에서 찾지 못해 영어로 둔 글자: {missing}")


# 스킬 탭 사용 팁 (여러 줄 [[ ]] 글자라 통째로 바꿉니다)
SKILLS_TIPS = ("""^7Usage Tips:
- You can copy/paste socket groups using Ctrl+C and Ctrl+V.
- Ctrl + Click to enable/disable socket groups.
- Ctrl + Right click to include/exclude in FullDPS calculations.
- Right click to set as the Main skill group.
""", """^7사용 팁:
- Ctrl+C, Ctrl+V로 소켓 그룹을 복사하고 붙여넣을 수 있어요.
- Ctrl + 클릭: 소켓 그룹 켜기/끄기
- Ctrl + 오른쪽 클릭: 전체 DPS 계산에 넣기/빼기
- 오른쪽 클릭: 주요 스킬 그룹으로 지정
""")


def patch_skills(src: Path, screens: dict) -> None:
    for rel, texts in screens["skills"].items():
        patch_literals(src / rel, texts, f"스킬 탭({rel.split('/')[-1]})")
    path = src / "Classes" / "SkillsTab.lua"
    text = path.read_text(encoding="utf-8")
    # 목록 항목: label은 영어로 두고(선택·저장에 쓰임) 그릴 때 쓰는 koreanLabel을 붙입니다.
    done = 0
    for en, ko in screens["skills_lists"].items():
        pattern = re.compile(r'(label = ' + re.escape(lua_string(en)) + r')(\s*[,}])')
        text, n = pattern.subn(lambda m: f"{m.group(1)}, koreanLabel = {lua_string(ko)}{m.group(2)}", text)
        done += n
    tips = text.count(SKILLS_TIPS[0]) == 1
    text = text.replace(SKILLS_TIPS[0], SKILLS_TIPS[1])
    path.write_text(text, encoding="utf-8")
    print(f"한글 화면 글자: 스킬 탭 목록 항목 {done}곳, 사용 팁 {'바꿈' if tips else '못 찾음'}")


LABEL_DRAWS = [
    # 왼쪽 능력치 목록 (두 곳), 비교 툴팁의 "+52 Total Life" 같은 줄
    ("labelColor..statData.label..\":\"", "labelColor..gachaKoreanLabel(statData.label)..\":\""),
    ("s_format(\"%s%s %s\", color, valStr, statData.label)", "s_format(\"%s%s %s\", color, valStr, gachaKoreanLabel(statData.label))"),
]


def patch_ui(src: Path) -> None:
    ui = json.loads(KOREAN_UI.read_text(encoding="utf-8"))
    # 계산·설정 탭 글자(korean_screens.json)도 같은 표에 넣습니다. 겹치면 왼쪽 능력치 목록의 번역을 씁니다.
    screens = json.loads(KOREAN_SCREENS.read_text(encoding="utf-8"))
    labels = {**screens["compare"], **screens["config"], **screens["calcs"], **ui["labels"]}
    lines = ["-- PoE Tools: 화면 글자의 한글 (tools/pob/korean_ui.json, korean_screens.json)", "return {"]
    lines += [f"\t[{lua_string(en)}] = {lua_string(ko)}," for en, ko in sorted(labels.items())]
    lines.append("}")
    (src / "Data" / "KoreanUI.lua").write_text("\n".join(lines) + "\n", encoding="utf-8")

    build = src / "Modules" / "Build.lua"
    text = build.read_text(encoding="utf-8")
    done, missing = 0, []
    for old, new in LABEL_DRAWS + [tuple(pair) for pair in ui["buttons"]]:
        old, new = spaced_replacement(text, old, new)
        if old in text:
            text = text.replace(old, new)
            done += 1
        else:
            missing.append(old)
    build.write_text(LABEL_HELPER + text, encoding="utf-8")
    print(f"한글 화면 글자: 능력치 이름 {len(ui['labels'])}개, 바꾼 곳 {done}곳")
    if missing:
        print(f"경고: Build.lua에서 찾지 못해 영어로 둔 곳 {len(missing)}곳: {missing}")


def lua_string(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "")
    return f'"{escaped}"'


# 트리 파일의 노드 블록과 이름. PoE 1은 `[123] = {`·`["name"] = "…"`, PoE 2는 `[123]={`·`name="…"` 모양입니다.
NODE_SPLIT = re.compile(r"\n\t\t\[(\d+)\] ?= ?\{")
NODE_NAME = re.compile(r'(?:\["name"\] = |\n\t\t\tname=)"((?:[^"\\]|\\.)*)"')
NOTABLE = re.compile(r'(?:\["isNotable"\] = |\bisNotable=|\["isKeystone"\] = |\bisKeystone=)true')


def english_names(tree_lua: Path) -> dict[str, str]:
    """트리 파일에서 주요·핵심 패시브의 영어 이름 (비교용 키 → 원래 이름)"""
    text = tree_lua.read_text(encoding="utf-8")
    names = {}
    for block in re.split(NODE_SPLIT, text)[2::2]:
        if NOTABLE.search(block):
            m = NODE_NAME.search(block)
            if m:
                name = m.group(1)
                names.setdefault(key(name), name)
    return names


def node_names(tree_lua: Path) -> dict[str, str]:
    """트리 파일의 모든 노드: 노드 번호(문자열) → 영어 이름"""
    text = tree_lua.read_text(encoding="utf-8")
    names = {}
    parts = re.split(NODE_SPLIT, text)
    for node_id, block in zip(parts[1::2], parts[2::2]):
        m = NODE_NAME.search(block)
        if m:
            names[node_id] = m.group(1)
    return names


def legion_names(legion_lua: Path) -> list[str]:
    text = legion_lua.read_text(encoding="utf-8")
    return sorted(set(re.findall(r'\["dn"\] = "((?:[^"\\]|\\.)*)"', text)))


def key(name: str) -> str:
    """crawl_timeless_korean.py의 key()와 같게 맞춥니다."""
    return re.sub(r"[^a-z0-9]", "", name.lower())


# 4) 나머지 화면 글자 (korean_screens.json의 ui_text, ui_blocks)
# 버튼·안내문·툴팁처럼 그리기에만 쓰는 줄에서만 따옴표 글자를 바꿉니다. 같은 글자가 비교(==, ~=)에 쓰인 곳은 건드리지 않습니다.
UI_LINE = re.compile(r"Control\(|new\(\"|DrawString|AddLine|tooltipText|Popup\(|ToTooltip\(|label\s*=|\.label\b|title\s*="
                     # 확인 창 버튼, 아이템 편집 버튼 글자, 여러 줄에 걸친 호출에서 글자 하나만 있는 줄
                     r"|placeButton\(|\"Add to build\"|^\s*\"(?:[^\"\\]|\\.)*\"\)?,?\s*$")
# 파일 전체가 툴팁 그리기용이라 줄 모양과 상관없이 바꿔도 되는 파일
UI_WHOLE_FILES = {"Classes/GemTooltip.lua"}

# 아이템 탭 장비 칸 이름: 칸 이름은 저장·계산에 쓰여서 그릴 때만 한글로 바꿉니다.
SLOT_HELPER = """-- PoE Tools: 장비 칸 이름을 그릴 때만 한글로 바꿉니다 (tools/pob/korean_tooltips.py)
local gachaSlotNames = {
	["Weapon 1"] = "무기 1", ["Weapon 2"] = "무기 2", ["Helmet"] = "투구", ["Body Armour"] = "갑옷",
	["Gloves"] = "장갑", ["Boots"] = "장화", ["Amulet"] = "목걸이", ["Ring 1"] = "반지 1", ["Ring 2"] = "반지 2",
	["Ring 3"] = "반지 3", ["Belt"] = "허리띠", ["Head"] = "머리", ["Body"] = "몸통", ["Arm"] = "팔", ["Leg"] = "다리",
	["Socket"] = "주얼 홈", ["Graft 1"] = "이식 1", ["Graft 2"] = "이식 2", ["Charm 1"] = "부적 1", ["Charm 2"] = "부적 2",
	["Charm 3"] = "부적 3", ["Quiver"] = "화살통", ["Offhand"] = "보조 무기",
}
local function gachaSlotLabel(label)
	if gachaSlotNames[label] then return gachaSlotNames[label] end
	local text = label:gsub("^Flask (%d)$", "플라스크 %1"):gsub("^Abyssal #(%d)$", "심연 홈 %1")
	text = text:gsub("^(.-) Swap$", function(name) return (gachaSlotNames[name] or name) .. " 교체" end)
	return text
end
"""
SLOT_DRAW = ('"^7"..self.label..":"', '"^7"..gachaSlotLabel(self.label)..":"')
# 드롭다운 글자(직업·전직·혈맹 이름, "None", "Default", 로드아웃 메뉴): 값은 직업 찾기·로드아웃 비교에 쓰여서
# 그릴 때만 한글로 바꿉니다 (korean_screens.json의 dropdown_labels). 목록에서 글자를 쳐서 찾는 중에는 영어 그대로 그립니다.
DROP_LABEL_HELPER = """-- PoE Tools: 드롭다운 글자를 그릴 때만 한글로 바꿉니다 (tools/pob/korean_tooltips.py)
local gachaDropLabels = {
%s
}
local function gachaDropLabel(label)
	return type(label) == "string" and gachaDropLabels[label] or label
end
"""
DROP_LABEL_DRAW = [
    # 닫힌 상자에 보이는 고른 값
    ('DrawString(0, 0, "LEFT", lineHeight, "VAR", selLabel or "")',
     'DrawString(0, 0, "LEFT", lineHeight, "VAR", gachaDropLabel(selLabel) or "")'),
    # 펼친 목록의 줄
    ('DrawString(0, y, "LEFT", lineHeight, "VAR", label)',
     'DrawString(0, y, "LEFT", lineHeight, "VAR", self:IsSearchActive() and label or gachaDropLabel(label))'),
    # 펼친 목록·상자 폭 계산 (두 곳)
    ('DrawStringWidth(lineHeight, "VAR", line or "")', 'DrawStringWidth(lineHeight, "VAR", gachaDropLabel(line) or "")'),
]


def lua_quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


# 툴팁은 "Equipping…"/"Removing…" 줄에서 비교 묶음을 새로 시작합니다. 한글로 바꾼 머리글("^7이 아이템을 …")도 같이 봅니다.
TOOLTIP_BLOCK = ('line:match("^.*(Removing)") == "Removing" then',
                 'line:match("^.*(Removing)") == "Removing" or line:find("^%^7이 아이템을 ") then')


# 젬 툴팁의 태그·설명·효과 줄 아래에 한글 줄을 붙입니다 (tools/korean_gems.json → Data/KoreanGems.lua, 효과 줄은 KoreanMods)
GEM_TEXT_HELPER = """-- PoE Tools: 젬 태그·설명·효과 줄의 한글 (tools/pob/korean_tooltips.py)
local gachaGemTexts
local function gachaGemKorean(tooltip, size, kind, text)
	if not text then return end
	if gachaGemTexts == nil then
		local ok, data = pcall(LoadModule, "Data/KoreanGems")
		gachaGemTexts = ok and type(data) == "table" and data or false
	end
	local korean
	if kind == "tags" then
		if not gachaGemTexts then return end
		local parts = { }
		for tag in text:gmatch("[^,]+") do
			tag = tag:match("^%s*(.-)%s*$")
			parts[#parts + 1] = gachaGemTexts.tags[tag] or tag
		end
		korean = table.concat(parts, ", ")
		if korean == text then return end
	elseif kind == "description" then
		korean = gachaGemTexts and gachaGemTexts.descriptions[text]
	else
		if gachaKoreanModLine == nil then
			local ok, translate = pcall(LoadModule, "Data/KoreanMods")
			gachaKoreanModLine = ok and type(translate) == "function" and translate or false
		end
		korean = gachaKoreanModLine and gachaKoreanModLine(text)
	end
	if korean then
		tooltip:AddLine(size, "^xBFB39C" .. korean, "FONTIN SC")
	end
end

"""
# (원본 줄, 그 뒤에 붙일 줄): 들여쓰기는 원본 줄을 따릅니다.
GEM_TEXT_LINES = [
    ('tooltip:AddLine(fontSizeBig, "^x7F7F7F" .. gemInstance.gemData.tagString, "FONTIN SC")',
     'gachaGemKorean(tooltip, fontSizeBig, "tags", gemInstance.gemData.tagString)'),
    ('tooltip:AddLine(fontSizeBig, colorCodes.GEM .. grantedEffect.description, "FONTIN SC")',
     'gachaGemKorean(tooltip, fontSizeBig, "description", grantedEffect.description)'),
    ('tooltip:AddLine(fontSizeBig, colorCodes.MAGIC .. line, "FONTIN SC")',
     'gachaGemKorean(tooltip, fontSizeBig, "stat", line)'),
]


def patch_gem_texts(src: Path, gems: dict) -> None:
    lines = ["-- PoE Tools: 젬 설명·태그의 한글 (tools/pob/korean_tooltips.py가 RePoE 데이터로 만듦)", "return {", "\tdescriptions = {"]
    lines += [f"\t\t[{lua_string(en)}] = {lua_string(ko)}," for en, ko in gems["descriptions"].items()]
    lines += ["\t},", "\ttags = {"]
    lines += [f"\t\t[{lua_string(en)}] = {lua_string(ko)}," for en, ko in gems["tags"].items()]
    lines += ["\t},", "}"]
    (src / "Data" / "KoreanGems.lua").write_text("\n".join(lines) + "\n", encoding="utf-8")
    path = src / "Classes" / "GemTooltip.lua"
    text = path.read_text(encoding="utf-8")
    done = 0
    for old, new in GEM_TEXT_LINES:
        pattern = re.compile(r"^([ \t]*)" + re.escape(old) + r"\n", re.M)
        text, n = pattern.subn(lambda m: m.group(0) + m.group(1) + new + "\n", text)
        done += n
    if done:
        path.write_text(GEM_TEXT_HELPER + text, encoding="utf-8")
    print(f"한글 툴팁: 젬 설명 {len(gems['descriptions'])}개·태그 {len(gems['tags'])}개, 넣은 곳 {done}곳")


def patch_ui_text(src: Path) -> None:
    screens = json.loads(KOREAN_SCREENS.read_text(encoding="utf-8"))
    total, missing = 0, []
    for rel, texts in screens["ui_text"].items():
        path = src / rel
        if not path.exists():
            missing.append(f"{rel} (파일 없음)")
            continue
        lines = path.read_text(encoding="utf-8").split("\n")
        used = dict.fromkeys(texts, 0)
        for i, line in enumerate(lines):
            if rel not in UI_WHOLE_FILES and not UI_LINE.search(line):
                continue
            for en, ko in texts.items():
                quoted = f'"{en}"'
                if quoted not in line:
                    continue
                # 비교에 쓰인 글자("..." == x, x ~= "...")는 그대로 둡니다.
                compare = re.compile(r'(?:==|~=)\s*' + re.escape(quoted) + r'|' + re.escape(quoted) + r'\s*(?:==|~=)')
                if compare.search(line):
                    continue
                line = line.replace(quoted, f'"{ko}"')
                used[en] += 1
            lines[i] = line
        path.write_text("\n".join(lines), encoding="utf-8")
        total += sum(used.values())
        missing += [f"{rel}: {en}" for en, n in used.items() if n == 0]
    blocks = 0
    for rel, old, new in screens["ui_blocks"]:
        path = src / rel
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if text.count(old) == 1:
            path.write_text(text.replace(old, new), encoding="utf-8")
            blocks += 1
        else:
            missing.append(f"{rel}: {old[:40]}")
    slot = src / "Classes" / "ItemSlotControl.lua"
    text = slot.read_text(encoding="utf-8")
    if text.count(SLOT_DRAW[0]) == 1:
        slot.write_text(SLOT_HELPER + text.replace(*SLOT_DRAW), encoding="utf-8")
        blocks += 1
    else:
        missing.append("ItemSlotControl.lua: 장비 칸 이름")
    tooltip = src / "Classes" / "Tooltip.lua"
    text = tooltip.read_text(encoding="utf-8")
    if text.count(TOOLTIP_BLOCK[0]) == 1:
        tooltip.write_text(text.replace(*TOOLTIP_BLOCK), encoding="utf-8")
        blocks += 1
    else:
        missing.append("Tooltip.lua: 비교 묶음 머리글")
    drop = src / "Classes" / "DropDownControl.lua"
    text = drop.read_text(encoding="utf-8")
    if all(text.count(old) >= 1 for old, _ in DROP_LABEL_DRAW):
        for old, new in DROP_LABEL_DRAW:
            text = text.replace(old, new)
        rows = ",\n".join(f"\t[{lua_quote(en)}] = {lua_quote(ko)}" for en, ko in screens["dropdown_labels"].items())
        drop.write_text(DROP_LABEL_HELPER % rows + text, encoding="utf-8")
        blocks += 1
    else:
        missing.append("DropDownControl.lua: 드롭다운 글자")
    print(f"한글 화면 글자: 버튼·안내문·툴팁 {total}곳, 여러 줄 글자·장비 칸 {blocks}곳")
    if missing:
        # 표는 PoE 1·PoE 2가 같이 쓰므로 한쪽에만 있는 글자는 다른 쪽에서 못 찾는 것이 정상입니다.
        print(f"참고: 이 PoB에 없어서 건너뛴 글자 {len(missing)}개 (예: {missing[:5]})")


def main(repo: Path, korean_json: Path, korean_stats: Path | None = None) -> None:
    src = repo / "src"
    # PoE 2는 주요 패시브 이름 표(timeless_korean.json)가 없어서 korean_tree.json(노드 번호별)만 씁니다.
    korean = json.loads(korean_json.read_text(encoding="utf-8")) if korean_json.exists() else {}
    korean.setdefault("tree", {})
    korean.setdefault("legion", {})

    entries: dict[str, tuple[str, list[str]]] = {}
    for tree_lua in sorted((src / "TreeData").glob("*/tree.lua")):
        for k, name in english_names(tree_lua).items():
            ko = korean["tree"].get(k)
            if ko and name not in entries:
                entries[name] = (ko["name"], ko["stats"])
    legion_lua = src / "Data" / "TimelessJewelData" / "LegionPassives.lua"
    for name in legion_names(legion_lua) if legion_lua.exists() else []:
        candidates = korean["legion"].get(key(name)) or []
        if name not in entries and candidates and candidates[0]["name"]:
            entries[name] = (candidates[0]["name"], [])
    # 작은 패시브·전직 노드: poedb 트리 데이터(korean_tree.json, 노드 번호별)를 PoB 트리의 노드 번호로 영어 이름과 맞춥니다.
    by_id: dict[int, tuple[str, str, list[str]]] = {}
    korean_tree = korean_json.with_name("korean_tree.json")
    if korean_tree.exists():
        tree_nodes = json.loads(korean_tree.read_text(encoding="utf-8"))["nodes"]
        added = 0
        for tree_lua in sorted((src / "TreeData").glob("*/tree.lua")):
            for node_id, name in node_names(tree_lua).items():
                ko = tree_nodes.get(node_id)
                if not ko:
                    continue
                # 같은 이름이라도 노드마다 효과가 다를 수 있어서 설명은 노드 번호로 찾게 둡니다.
                by_id[int(node_id)] = (name, ko["name"], ko["stats"])
                if name not in entries:
                    # 이름으로 찾는 곳(계산 탭 출처 이름 등)에는 이름만 넣습니다.
                    entries[name] = (ko["name"], [])
                    added += 1
        print(f"한글 툴팁: 트리 데이터 노드 {len(by_id)}개 (이름만 새로 채운 패시브 {added}개)")
    # 클러스터 주얼 패시브 이름: 게임 번역의 "# Added Passive Skill is 영어 이름" = "한글 이름 패시브 스킬 1개 추가"에서 가져옵니다.
    if korean_stats is not None:
        for name, ko_name in cluster_names(korean_stats).items():
            if name not in entries:
                entries[name] = (ko_name, [])

    lines = ["-- PoE Tools: 패시브 툴팁의 한글 이름·설명 (tools/pob/korean_tooltips.py가 poedb 데이터로 만듦)", "return {"]
    for name in sorted(entries):
        ko_name, stats = entries[name]
        stat_list = ", ".join(lua_string(s) for s in stats)
        lines.append(f"\t[{lua_string(name)}] = {{ name = {lua_string(ko_name)}, stats = {{ {stat_list} }} }},")
    for node_id in sorted(by_id):
        en_name, ko_name, stats = by_id[node_id]
        stat_list = ", ".join(lua_string(s) for s in stats)
        # en: 군단 주얼로 바뀐 노드는 번호가 같아도 이름이 달라서, 영어 이름이 같을 때만 씁니다.
        lines.append(f"\t[{node_id}] = {{ en = {lua_string(en_name)}, name = {lua_string(ko_name)}, stats = {{ {stat_list} }} }},")
    lines.append("}")
    (src / "Data" / "KoreanPassives.lua").write_text("\n".join(lines) + "\n", encoding="utf-8")

    if patch(src / "Classes" / "PassiveTreeView.lua", ANCHOR, KOREAN_BLOCK, "패시브 한글 툴팁"):
        print(f"한글 툴팁: 패시브 {len(entries)}개")
    if patch(src / "Classes" / "PassiveTreeView.lua", TREE_SEARCH_ANCHOR, TREE_SEARCH_BLOCK, "패시브 트리 한글 검색"):
        print("한글 검색: 패시브 트리 검색칸")

    patch_ui(src)
    patch_screens(src)
    patch_edit_control(src)

    if korean_stats is not None:
        count = write_korean_mods(src, korean_stats)
        if patch(src / "Classes" / "ItemsTab.lua", ITEM_ANCHOR, ITEM_BLOCK, "아이템 한글 툴팁"):
            print(f"한글 툴팁: 아이템 옵션 문장 {count}개")
        patch_affix_dropdown(src)
        korean_items = korean_stats.with_name("korean_items.json")
        if korean_items.exists():
            names = json.loads(korean_items.read_text(encoding="utf-8"))
            lines = ["-- PoE Tools: 아이템 한글 이름 (tools/pob/korean_tooltips.py가 RePoE 데이터로 만듦)", "return {"]
            lines += [f"\t[{lua_string(en)}] = {lua_string(ko)}," for en, ko in sorted(names.items())]
            lines.append("}")
            (src / "Data" / "KoreanItems.lua").write_text("\n".join(lines) + "\n", encoding="utf-8")
            if patch(src / "Classes" / "ItemsTab.lua", NAME_ANCHOR, NAME_BLOCK, "아이템 한글 이름"):
                print(f"한글 툴팁: 아이템·젬 이름 {len(names)}개")
            # 아이템 목록 검색: SEARCH_BLOCK을 SEARCH_ANCHOR 앞에 넣습니다.
            item_db = src / "Classes" / "ItemDBControl.lua"
            text = item_db.read_text(encoding="utf-8")
            if SEARCH_ANCHOR in text:
                text = text.replace(SEARCH_ANCHOR, SEARCH_BLOCK + SEARCH_ANCHOR, 1)
                print("한글 검색: 아이템 목록")
                if text.count(SEARCH_FLAG_ANCHOR) == 1:
                    text = text.replace(SEARCH_FLAG_ANCHOR, SEARCH_FLAG)
                    print("한글 입력: 아이템 목록 검색칸에서 자동으로 열기")
                else:
                    print("경고: ItemDBControl.lua에서 검색칸 표시 자리를 찾지 못해 자동으로 열기를 건너뜁니다.")
                item_db.write_text(text, encoding="utf-8")
            else:
                print("경고: ItemDBControl.lua에서 한글 검색을 넣을 자리를 찾지 못해 건너뜁니다.")
            gem_tooltip = src / "Classes" / "GemTooltip.lua"
            text = gem_tooltip.read_text(encoding="utf-8")
            if GEM_ANCHOR in text:
                gem_tooltip.write_text(text.replace(GEM_ANCHOR, GEM_ANCHOR + GEM_BLOCK), encoding="utf-8")
                print(f"한글 툴팁: 젬 이름 ({text.count(GEM_ANCHOR)}곳)")
            elif patch(gem_tooltip, GEM_ANCHOR, GEM_BLOCK, "젬 한글 이름"):
                # PoE 2 PoB: 제목이 한 곳뿐이라 POE2_ANCHORS의 자리에 넣습니다.
                print("한글 툴팁: 젬 이름 (1곳)")
            patch_gem_names(src)
            patch_breakdown(src)
            patch_cluster_tooltip(src)
            patch_config_tooltips(src)
        korean_gems = korean_stats.with_name("korean_gems.json")
        if korean_gems.exists():
            patch_gem_texts(src, json.loads(korean_gems.read_text(encoding="utf-8")))

    # 다른 패치가 영어 글자를 자리로 찾으므로 화면 글자 바꾸기는 맨 마지막에 합니다.
    patch_ui_text(src)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) == 4 else None)
