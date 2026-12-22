using System.Text;

namespace PoETools.Web.Core;

// PoE 거래소 앱(PoE_TradeSearch)의 지도 정규식(Core/Maps/MapRegexBuilder.cs)을 옮긴 것입니다.
// 옵션 목록은 PoE 1 지도는 tools/build_map_mods.py(map-mods.json), PoE 2 경로석·서판은
// tools/build_poe2_map_mods.py(poe2-map-mods.json)가 만듭니다.
// PoE 2에서 더한 것: 같은 옵션의 다른 모양(단수형 등), 한글 자모 비교, 서판 사용 횟수, 경로석 등급.

/// <summary>정규식을 만들 게임 클라이언트 언어. 게임 검색창은 화면에 보이는 글자로 찾는다.</summary>
public enum MapLanguage { Korean, English }

/// <summary>
/// 지도 옵션 하나: 영문/한글 문구. Also*는 같은 옵션이 게임에서 달리 보이는 모양(값이 1일 때의 단수형 등)이고,
/// 정규식 조각은 모든 모양에 걸려야 한다. Group은 목록에 보여 줄 분류(서판 종류 등).
/// </summary>
public sealed record MapModEntry(string English, string? Korean, string? Group = null,
                                 IReadOnlyList<string>? AlsoEnglish = null, IReadOnlyList<string>? AlsoKorean = null)
{
    /// <summary>그 언어의 문구. 한글 문구가 없으면 null.</summary>
    public string? Text(MapLanguage language) => language == MapLanguage.Korean ? Korean : English;

    /// <summary>그 언어의 모든 모양(첫째가 대표 문구). 그 언어 문구가 없으면 빈 목록.</summary>
    public IReadOnlyList<string> Texts(MapLanguage language) => Text(language) is { } text
        ? [text, .. (language == MapLanguage.Korean ? AlsoKorean : AlsoEnglish) ?? []]
        : [];

    /// <summary>목록에 보여줄 이름: 한글이 있으면 한글, 없으면 영문.</summary>
    public string DisplayText => Korean ?? English;
}

/// <summary>지도 머리 줄 수치 하나("Atlas Drops: +86%"). En/Ko는 콜론 앞 글자, 비면 그 언어에서 못 쓴다.</summary>
public sealed record MapHeader(string Id, string Label, string? En = null, string? Ko = null, string? Hint = null);

/// <summary>map-mods.json(PoE 1), poe2-map-mods.json의 waystone·tablet 모양. Types는 서판 종류(고정 옵션 첫 줄).</summary>
public sealed record MapModData(List<MapHeader>? Headers, List<MapModJson>? Mods, List<string>? OthersEn, List<string>? OthersKo,
                                List<MapTypeJson>? Types = null);

public sealed record MapModJson(string En, string? Ko, string? Group = null, List<string>? AlsoEn = null, List<string>? AlsoKo = null);

public sealed record MapTypeJson(string Id, string Label, string En, string? Ko);

/// <summary>poe2-map-mods.json 모양.</summary>
public sealed record Poe2MapData(MapModData? Waystone, MapModData? Tablet);

/// <summary>정규식에서 고를 옵션 목록과, 정규식 글자가 걸리면 안 되는 목록 밖 지도 줄.</summary>
public sealed class MapModCatalog
{
    /// <param name="decomposeHangul">
    /// PoE 2: 게임 검색이 한글을 자모로 풀어 비교하는 것으로 보여(poe2.re의 한글 정규식이 자모 조각을 씀),
    /// 조각이 다른 줄에 걸리는지 자모로 풀어서 검사한다. 조각 자체는 완성형으로 낸다.
    /// </param>
    public MapModCatalog(MapModData data, bool decomposeHangul = false)
    {
        Headers = data.Headers ?? [];
        Mods = (data.Mods ?? []).Select(m => new MapModEntry(m.En, m.Ko, m.Group, m.AlsoEn, m.AlsoKo)).ToList();
        OtherEnglish = data.OthersEn ?? [];
        OtherKorean = data.OthersKo ?? [];
        Types = (data.Types ?? []).Select(t => new MapModEntry(t.En, t.Ko, t.Label)).ToList();
        TypeIds = (data.Types ?? []).Select(t => t.Id).ToList();
        DecomposeHangul = decomposeHangul;
    }

    private MapModCatalog(IReadOnlyList<MapModEntry> mods, IReadOnlyList<string> otherEnglish, IReadOnlyList<string> otherKorean,
                          bool decomposeHangul)
    {
        Headers = [];
        Mods = mods;
        OtherEnglish = otherEnglish;
        OtherKorean = otherKorean;
        Types = [];
        TypeIds = [];
        DecomposeHangul = decomposeHangul;
    }

    /// <summary>서판 종류만 고르는 목록: 종류 줄끼리, 그리고 옵션·다른 줄과 겹치지 않는 조각을 찾는다.</summary>
    public MapModCatalog TypeCatalog()
    {
        // 다른 줄 목록에는 종류 줄 자신도 들어 있으므로 빼야 종류 줄 안의 짧은 조각을 찾을 수 있다.
        var typeTexts = Types.SelectMany(t => t.Texts(MapLanguage.English).Concat(t.Texts(MapLanguage.Korean))).ToHashSet();
        return new(Types,
            [.. OtherEnglish.Where(t => !typeTexts.Contains(t)), .. Mods.SelectMany(m => m.Texts(MapLanguage.English))],
            [.. OtherKorean.Where(t => !typeTexts.Contains(t)), .. Mods.SelectMany(m => m.Texts(MapLanguage.Korean))], DecomposeHangul);
    }

    /// <summary>서판 종류(고정 옵션 첫 줄). Group이 화면 이름.</summary>
    public IReadOnlyList<MapModEntry> Types { get; }
    public IReadOnlyList<string> TypeIds { get; }
    public bool DecomposeHangul { get; }

    public IReadOnlyList<MapHeader> Headers { get; }
    public IReadOnlyList<MapModEntry> Mods { get; }
    public IReadOnlyList<string> OtherEnglish { get; }
    public IReadOnlyList<string> OtherKorean { get; }

    public IReadOnlyList<string> Others(MapLanguage language) => language == MapLanguage.Korean ? OtherKorean : OtherEnglish;
}

/// <summary>정규식을 만들 조건: 피할 옵션, 원하는 옵션, 머리 줄 최소 수치(id → 최소값).</summary>
public sealed class MapRegexRequest
{
    /// <summary>하나라도 있으면 표시하지 않는다.</summary>
    public List<MapModEntry> Avoid { get; } = [];

    /// <summary>있어야 표시한다. <see cref="WantAll"/>이 false면 하나라도, true면 모두.</summary>
    public List<MapModEntry> Want { get; } = [];
    public bool WantAll { get; set; }

    public Dictionary<string, int> HeaderMins { get; } = [];

    /// <summary>머리 줄 수치 조건: false면 모두 맞아야, true면 하나라도 맞으면 된다.</summary>
    public bool HeaderAny { get; set; }
}

/// <summary>만든 정규식과, 그 언어 문구가 없어 빠진 조건.</summary>
public sealed record MapRegexResult(string Regex, IReadOnlyList<string> Skipped)
{
    /// <summary>게임 창고/상점 검색창의 글자 수 제한.</summary>
    public const int GameLimit = 250;

    public int Length => Regex.Length;
    public bool TooLong => Length > GameLimit;
}

/// <summary>
/// 게임 검색창(창고, 상점)에 붙여 넣을 지도 정규식을 만든다.
/// 따옴표 묶음 여러 개는 모두 맞아야 하고(그리고), 묶음 안의 |는 하나라도(또는), 앞의 !는 반대다.
/// 예: "!반사|재생 불가|from$" "허상|환기자" "획득물:.*(9.|8[6-9]|\d..)%". 끝의 $는 그 글자로 끝나는 줄.
/// </summary>
public static class MapRegexBuilder
{
    // 정규식에서 뜻이 있는 글자. 고른 글자 조각에는 넣지 않는다(이스케이프 없이 쓰려고).
    private const string Special = "\\.+*?()[]{}|^$\"";

    public static MapRegexResult Build(MapRegexRequest request, MapLanguage language, MapModCatalog catalog,
                                       IEnumerable<MapHeader> headers)
    {
        var groups = new List<string>();
        var skipped = new List<string>();

        var fold = Folder(catalog, language);

        // 피할 옵션: "!a|b" (하나라도 있으면 빼기)
        var avoid = Texts(request.Avoid, language, skipped);
        if (avoid.Count > 0)
            groups.Add("\"!" + string.Join("|", Tokens(avoid, catalog, language, fold)) + "\"");

        // 원하는 옵션: 하나라도면 "a|b", 모두면 옵션마다 "a" "b" (따옴표 묶음끼리는 모두 맞아야 한다).
        // 옵션 하나에 모양이 여럿이면 그 옵션의 묶음 안에서 |로 잇는다.
        var want = Texts(request.Want, language, skipped);
        if (want.Count > 0)
        {
            if (request.WantAll)
                groups.AddRange(want.Select(variants => "\"" + string.Join("|", Tokens([variants], catalog, language, fold, want)) + "\""));
            else
                groups.Add("\"" + string.Join("|", Tokens(want, catalog, language, fold)) + "\"");
        }

        // 머리 줄 수치: "Atlas Drops: +86%" → "drops:.*(9.|8[6-9]|\d..)%"
        var headerList = headers.ToList();
        var headerGroups = new List<string>();
        foreach (var header in headerList)
        {
            if (!request.HeaderMins.TryGetValue(header.Id, out var min) || min <= 0)
                continue;
            var label = language == MapLanguage.Korean ? header.Ko : header.En;
            if (string.IsNullOrWhiteSpace(label))
            {
                skipped.Add(header.Label);
                continue;
            }
            headerGroups.Add($"{HeaderKey(label, headerList, catalog, language, fold)}.*({AtLeast(min)})%");
        }
        if (request.HeaderAny && headerGroups.Count > 1)
            groups.Add("\"" + string.Join("|", headerGroups) + "\"");
        else
            groups.AddRange(headerGroups.Select(g => "\"" + g + "\""));

        return new MapRegexResult(string.Join(" ", groups), skipped);
    }

    /// <summary>
    /// 머리 줄 이름의 짧은 끝부분 + ":"(예: "drops:", "획득물:"). 콜론을 붙여서 "Quality (Rarity): +20%" 같은
    /// 품질 줄에는 걸리지 않고, 다른 머리 줄(":"을 붙인 것)과 지도 옵션 글자에는 없는 것 중 가장 짧은 것을 쓴다.
    /// </summary>
    private static string HeaderKey(string label, IReadOnlyList<MapHeader> headers, MapModCatalog catalog,
                                    MapLanguage language, Func<string, string> fold)
    {
        var lower = label.Trim().ToLowerInvariant();
        var others = headers.Select(h => language == MapLanguage.Korean ? h.Ko : h.En)
            .Where(t => !string.IsNullOrWhiteSpace(t) && !string.Equals(t.Trim(), label.Trim(), StringComparison.OrdinalIgnoreCase))
            .Select(t => t!.Trim().ToLowerInvariant() + ":")
            .Concat(catalog.Mods.SelectMany(m => m.Texts(language)).Select(t => t.ToLowerInvariant()))
            .Concat(catalog.Others(language).Select(t => t.ToLowerInvariant()))
            .Select(fold)
            .ToList();
        // 짧으면 모르는 줄("Quality: +20%" 등)에 걸릴 수 있어 영문 5글자, 한글 3글자부터.
        int minLength = language == MapLanguage.Korean ? 3 : 5;
        for (int length = Math.Min(minLength, lower.Length); length < lower.Length; length++)
        {
            var key = lower[^length..] + ":";
            if (key[0] != ' ' && !others.Any(o => o.Contains(fold(key), StringComparison.Ordinal)))
                return key;
        }
        return lower + ":";
    }

    /// <summary>고른 옵션마다 그 언어의 모든 모양. 그 언어 문구가 없는 옵션은 <paramref name="skipped"/>에 넣는다.</summary>
    private static List<IReadOnlyList<string>> Texts(IEnumerable<MapModEntry> mods, MapLanguage language, List<string> skipped)
    {
        var texts = new List<IReadOnlyList<string>>();
        foreach (var mod in mods)
        {
            var variants = mod.Texts(language);
            if (variants.Count > 0) texts.Add(variants);
            else skipped.Add(mod.DisplayText);
        }
        return texts;
    }

    /// <summary>
    /// 고른 옵션들(모든 모양)을 덮는 조각. 조각은 고르지 않은 옵션과 다른 지도 줄에는 없어야 한다.
    /// <paramref name="selectedAll"/>: 고른 옵션 전체(원하는 옵션 "모두"에서 옵션 하나씩 조각을 만들 때도
    /// 다른 고른 옵션을 "다른 줄"로 보지 않는다 - 예전과 같은 동작).
    /// </summary>
    private static IReadOnlyList<string> Tokens(List<IReadOnlyList<string>> texts, MapModCatalog catalog, MapLanguage language,
                                                Func<string, string> fold, List<IReadOnlyList<string>>? selectedAll = null)
    {
        var selected = (selectedAll ?? texts).SelectMany(v => v).ToHashSet();
        var others = catalog.Mods.SelectMany(m => m.Texts(language))
            .Where(t => !selected.Contains(t))
            .Concat(catalog.Others(language))
            .Select(t => fold(t.ToLowerInvariant()))
            .ToList();
        // 너무 짧으면 지도 이름(무작위 희귀 이름)에 걸릴 수 있어 영문 4글자, 한글 3글자부터 쓴다.
        int minLength = language == MapLanguage.Korean ? 3 : 4;
        return CoverTokens(texts.SelectMany(v => v).ToList(), others, minLength, fold);
    }

    /// <summary>한글 자모 비교를 쓰는 목록이면 완성형 한글을 자모로 푼다(검사용, 조각은 완성형 그대로).</summary>
    private static Func<string, string> Folder(MapModCatalog catalog, MapLanguage language) =>
        catalog.DecomposeHangul && language == MapLanguage.Korean ? DecomposeHangul : static s => s;

    /// <summary>
    /// 완성형 한글(가~힣)을 첫소리·가운뎃소리·끝소리 자모로 푼다(유니코드 NFD와 같음).
    /// 예: "각"은 "가" 뒤에 ㄱ이 붙은 모양이라, 자모로 비교하면 조각 "가"가 "각"에도 걸린다.
    /// </summary>
    public static string DecomposeHangul(string text)
    {
        var sb = new StringBuilder(text.Length * 3);
        foreach (var c in text)
        {
            int index = c - 0xAC00;
            if (index < 0 || index >= 11172)
            {
                sb.Append(c);
                continue;
            }
            sb.Append((char)(0x1100 + index / 588));
            sb.Append((char)(0x1161 + index % 588 / 28));
            if (index % 28 != 0)
                sb.Append((char)(0x11A7 + index % 28));
        }
        return sb.ToString();
    }

    /// <summary>
    /// 고른 문구마다 다른 문구(<paramref name="others"/>)에는 없는 가장 짧은 조각을 찾는다. 이미 고른 조각에
    /// 걸리는 문구는 따로 조각을 만들지 않는다(예: "th e" 하나로 Elemental Weakness와 Enfeeble을 함께 잡음).
    /// </summary>
    public static IReadOnlyList<string> CoverTokens(IReadOnlyList<string> texts, IReadOnlyList<string> others, int minLength,
                                                    Func<string, string>? fold = null)
    {
        var f = fold ?? (static s => s);
        var lowered = texts.Select(t => t.ToLowerInvariant()).Distinct().ToList();
        var candidates = lowered.Select(t => (Text: t, Token: ShortestUnique(t, others, minLength, fold))).ToList();

        var tokens = new List<string>();
        // 여러 문구를 한꺼번에 잡는 조각을 먼저 쓴다. 같으면 짧은 것부터.
        foreach (var (text, token) in candidates
                     .OrderByDescending(c => lowered.Count(t => Matches(f(t), f(c.Token))))
                     .ThenBy(c => c.Token.Length))
        {
            if (tokens.Any(t => Matches(f(text), f(t))))
                continue;
            tokens.Add(token);
        }
        return tokens;
    }

    /// <summary>
    /// <paramref name="text"/>의 고정 글자(숫자, #, 정규식 기호 사이) 중 <paramref name="others"/> 어디에도 없는
    /// 가장 짧은 조각. 한 조각으로 안 되면(예: "물리 피해의 #%를 반사"와 "물리 피해의 #%를 추가 카오스...")
    /// 숫자 앞뒤 조각을 ".*"로 잇는다("피해의.*를 반사"). 그래도 없으면 가장 긴 고정 글자를 쓴다.
    /// 줄 끝 조각은 "$"를 붙여 그 글자로 끝나는 줄만 잡을 수 있다: "Players cannot Block"은
    /// "Players cannot Block Spell Damage" 안에 통째로 들어 있지만 "lock$"으로 구분된다.
    /// </summary>
    /// <param name="others">다른 줄. <paramref name="fold"/>가 있으면 이미 그것으로 바꾼 글자.</param>
    public static string ShortestUnique(string text, IReadOnlyList<string> others, int minLength, Func<string, string>? fold = null)
    {
        var f = fold ?? (static s => s);
        var lower = text.ToLowerInvariant();
        var fragments = Fragments(lower).ToList();
        int longest = fragments.Count == 0 ? 0 : fragments.Max(f => f.Text.Length);
        for (int length = Math.Min(minLength, longest); length <= longest; length++)
        {
            foreach (var (fragment, _, _) in fragments)
            {
                for (int start = 0; start + length <= fragment.Length; start++)
                {
                    var piece = fragment.Substring(start, length);
                    if (piece[0] == ' ' || piece[^1] == ' ')
                        continue;
                    if (!others.Any(o => o.Contains(f(piece), StringComparison.Ordinal)))
                        return piece;
                }
            }
            // 같은 길이의 줄 끝 조각 + "$" (한 글자 더 길다)
            foreach (var (fragment, _, endsLine) in fragments)
            {
                if (!endsLine || length > fragment.Length)
                    continue;
                var token = fragment[^length..] + "$";
                if (token[0] != ' ' && !others.Any(o => Matches(o, f(token))))
                    return token;
            }
        }

        // 앞 조각의 끝 + ".*" + 뒷 조각의 시작. 줄이 바뀌는 곳은 잇지 않는다.
        string? best = null;
        for (int i = 1; i < fragments.Count; i++)
        {
            if (!fragments[i].JoinsPrevious)
                continue;
            var (a, b) = (fragments[i - 1].Text, fragments[i].Text);
            for (int total = 2; total <= a.Length + b.Length && (best is null || total + 2 < best.Length); total++)
            {
                for (int x = Math.Max(1, total - b.Length); x <= Math.Min(a.Length, total - 1); x++)
                {
                    var head = a[^x..];
                    var tail = b[..(total - x)];
                    if (head[0] == ' ' || tail[^1] == ' ')
                        continue;
                    var token = head + ".*" + tail;
                    if (token.Length - 2 < minLength || others.Any(o => Matches(o, f(token))))
                        continue;
                    best = token;
                    break;
                }
                if (best is not null && best.Length == total + 2)
                    break;
            }
        }
        if (best is not null)
            return best;
        // 다른 옵션 글자 안에 통째로 들어 있는 옵션(예: "Players cannot Block" ⊂ "... Block Spell Damage")은
        // 구분할 수 없다. 그래도 첫 줄 전체를 ".*"로 이어서 최대한 좁게 잡는다("지역 .* 증가").
        var firstLine = fragments.TakeWhile((f, i) => i == 0 || f.JoinsPrevious).Select(f => f.Text);
        var whole = string.Join(".*", firstLine).Trim();
        return whole.Length > 0 ? whole : lower;
    }

    /// <summary>
    /// 조각(".*"로 이은 것, 끝의 "$" 포함)이 글자에 들어 있는지. 대소문자는 이미 맞췄다고 본다.
    /// "$"는 줄 끝(줄바꿈 앞이나 글자 끝)에 맞는다.
    /// </summary>
    public static bool Matches(string text, string token)
    {
        bool anchored = token.EndsWith('$');
        var parts = (anchored ? token[..^1] : token).Split(".*");
        int at = 0;
        for (int i = 0; i < parts.Length; i++)
        {
            var part = parts[i];
            bool last = i == parts.Length - 1;
            int found = text.IndexOf(part, at, StringComparison.Ordinal);
            while (true)
            {
                // ".*"의 "."은 줄바꿈에 맞지 않는다.
                if (found < 0 || (i > 0 && text.IndexOf('\n', at, found - at) >= 0))
                    return false;
                int end = found + part.Length;
                if (!(last && anchored) || end == text.Length || text[end] == '\n')
                    break;
                found = text.IndexOf(part, found + 1, StringComparison.Ordinal);
            }
            at = found + part.Length;
        }
        return true;
    }

    // 게임에서는 # 자리에 숫자가, 줄바꿈 자리에 다른 줄이 오므로 그 사이의 고정 글자만 쓴다.
    // JoinsPrevious = 앞 조각과 같은 줄이라 ".*"로 이을 수 있다. EndsLine = 조각 바로 뒤가 줄 끝이다.
    private static IEnumerable<(string Text, bool JoinsPrevious, bool EndsLine)> Fragments(string text)
    {
        var current = new StringBuilder();
        bool sameLine = false;
        foreach (var c in text)
        {
            if (c == '#' || c == '%' || c == '\n' || char.IsDigit(c) || Special.Contains(c))
            {
                if (current.Length > 0)
                {
                    yield return (current.ToString(), sameLine, c == '\n');
                    sameLine = true;
                    current.Clear();
                }
                if (c == '\n')
                    sameLine = false;
                continue;
            }
            current.Append(c);
        }
        if (current.Length > 0) yield return (current.ToString(), sameLine, true);
    }

    /// <summary>
    /// <paramref name="min"/> 이상인 1~3자리 정수에 맞는 짧은 정규식(괄호 없이 |로 이은 것).
    /// 예: 86 → "9.|8[6-9]|\d..". 뒤에 "%"가 붙으므로 맞는 글자는 늘 수의 끝자리들이고, 수의 끝자리는
    /// 그 수보다 크지 않으므로 맞으면 그 수도 <paramref name="min"/> 이상이다. 그래서 "."과 "\d"로 줄여도 된다.
    /// </summary>
    public static string AtLeast(int min)
    {
        min = Math.Clamp(min, 0, 999);
        var digits = min.ToString(System.Globalization.CultureInfo.InvariantCulture);
        int k = digits.Length;
        var alternatives = new List<string>();

        for (int i = 0; i < k; i++)
        {
            var prefix = digits[..i];
            int d = digits[i] - '0';
            // 뒤 자리가 모두 0이면(마지막 자리 포함) 이 자리부터 d 이상, 뒤는 아무 글자.
            if (digits[(i + 1)..].All(c => c == '0'))
            {
                alternatives.Add(prefix + Range(d, 9) + new string('.', k - i - 1));
                break;
            }
            if (d < 9)
                alternatives.Add(prefix + Range(d + 1, 9) + new string('.', k - i - 1));
        }
        for (int length = k + 1; length <= 3; length++)
            alternatives.Add("\\d" + new string('.', length - 1));

        return string.Join("|", alternatives);
    }

    /// <summary>
    /// 서판 사용 횟수 <paramref name="min"/>회 이상. 영문 "10 uses remaining"(1이면 "1 use remaining"),
    /// 한글 "잔여 사용 횟수 10회"(poe2db 게임 문구). 수 뒤에 " us"/"회"가 붙으므로 <see cref="AtLeast"/>와 같은
    /// 끝자리 방식이 맞고, 숫자 자리는 "\d"로 쓴다.
    /// </summary>
    public static string UsesAtLeast(int min, MapLanguage language)
    {
        var number = AtLeast(Math.Clamp(min, 1, 99)).Replace(".", "\\d");
        return language == MapLanguage.Korean ? $"\"횟수 ({number})회\"" : $"\"({number}) us\"";
    }

    /// <summary>
    /// 경로석 등급 <paramref name="min"/>~<paramref name="max"/>. 기본 아이템 이름 "Waystone (Tier 15)"·"경로석 (15등급)".
    /// 앞뒤 글자("ier "와 ")", "("와 "등급")로 수 전체를 잡는다.
    /// </summary>
    public static string TierRange(int min, int max, MapLanguage language)
    {
        var numbers = Enumerable.Range(min, Math.Max(0, max - min + 1)).ToList();
        var parts = new List<string>();
        var small = numbers.Where(n => n < 10).ToList();
        var large = numbers.Where(n => n >= 10).Select(n => n - 10).ToList();
        if (small.Count > 0) parts.Add(Range(small[0], small[^1]));
        if (large.Count > 0) parts.Add("1" + Range(large[0], large[^1]));
        var number = string.Join("|", parts);
        return language == MapLanguage.Korean ? $"\"\\(({number})등급\"" : $"\"ier ({number})\\)\"";
    }

    /// <summary>
    /// 경로석 부활 횟수 <paramref name="min"/>~<paramref name="max"/>(0~9). 머리 줄 "Revives Available: 2"·"부활 횟수: 2".
    /// 옵션이 많을수록 줄어드는 편이지만, 옵션 6개에 부활 2인 1.0 경로석도 있어 옵션 개수와 정확히 맞지는 않는다.
    /// </summary>
    public static string RevivesRange(int min, int max, MapLanguage language)
    {
        var number = Range(Math.Clamp(min, 0, 9), Math.Clamp(max, 0, 9));
        return language == MapLanguage.Korean ? $"\"활 횟수: {number}\"" : $"\"le: {number}\"";
    }

    /// <summary>경로석 희귀도 줄 "Rarity: Rare"·"아이템 희귀도: 희귀". 고른 것 중 하나라도(0=일반, 1=마법, 2=희귀).</summary>
    public static string RarityAny(IEnumerable<int> rarities, MapLanguage language)
    {
        string[] names = language == MapLanguage.Korean ? ["일", "마", "희"] : ["n", "m", "r"];
        var picked = rarities.Distinct().Order().Select(r => names[r]).ToList();
        var body = picked.Count == 1 ? picked[0] : "(" + string.Join("|", picked) + ")";
        return language == MapLanguage.Korean ? $"\"도: {body}\"" : $"\"y: {body}\"";
    }

    /// <summary>타락 줄 "Corrupted"·"타락"이 있는 것(<paramref name="corrupted"/>) 또는 없는 것.</summary>
    public static string Corruption(bool corrupted, MapLanguage language)
    {
        var word = language == MapLanguage.Korean ? "타락" : "corr";
        return corrupted ? $"\"{word}\"" : $"\"!{word}\"";
    }

    private static string Range(int lo, int hi) => lo == hi ? lo.ToString() : lo == 0 && hi == 9 ? "\\d" : $"[{lo}-{hi}]";
}
