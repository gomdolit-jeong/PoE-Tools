namespace PoETools.Web.Core;

// tools/crawl_starter_builds.py 가 만드는 wwwroot/data/starter-builds.json 의 모양입니다.

public sealed record StarterBuildData(
    string? UpdatedAt,
    Season? Season,
    MobalyticsList? Mobalytics,
    NinjaList? Ninja,
    Dictionary<string, string>? KoreanNames,
    // PoE 2 목록 (같은 모양, "poe2" 키). PoE 2 쪽에는 Poe2가 없습니다.
    StarterBuildData? Poe2 = null,
    // PoE 2 전직 → 직업 (poe.ninja 순위를 직업 색으로 칠할 때)
    Dictionary<string, string>? AscendancyClass = null)
{
    /// <summary>뽑기 목록의 한글 이름을 먼저 쓰고, 없으면 poedb에서 받아 둔 이름을 씁니다.</summary>
    public string? Korean(string? english) =>
        PoeData.Korean(english) ?? Received(english);

    /// <summary>받아 둔 한글 이름만 봅니다 (PoE 2는 PoE 1 뽑기 목록과 이름이 겹쳐도 번역이 다를 수 있음).</summary>
    public string? Received(string? english) =>
        english is not null && KoreanNames?.TryGetValue(english, out var korean) == true ? korean : null;
}

/// <summary>공식 패치 노트에서 읽은 이번 리그 (예: 3.30 Covens of Umbra). Korean은 카카오 공식 패치 노트의 한글 이름 (예: 움브라의 마녀단)</summary>
public sealed record Season(string Version, string Name, string? Korean = null)
{
    public override string ToString() => string.IsNullOrEmpty(Version) ? Display : $"{Version} {Display}";

    public string Display => Korean ?? Name;
}

public sealed record MobalyticsList(string Source, MobalyticsBuild[] Builds);

public sealed record MobalyticsBuild(
    string Name,
    string? Class,
    string? Ascendancy,
    string? Patch,
    string? Author,
    int Favorites,
    string? UpdatedAt,
    string Url);

public sealed record NinjaList(
    string Source,
    string League,
    string LeagueUrl,
    int Characters,
    NinjaEntry[] Top);

// PoE 2는 전직 순위만 있어서 Skill이 없습니다.
public sealed record NinjaEntry(string Ascendancy, string? Skill, double Percentage, int Trend);
