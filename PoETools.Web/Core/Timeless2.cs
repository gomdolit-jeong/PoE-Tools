using System.Net.Http.Json;
using System.Text.Json;

namespace PoETools.Web.Core;

/// <summary>
/// PoE 2 군단 주얼의 정복자. KeystoneId는 PoB-PoE2 LegionPassives.lua의 "{세력}_keystone_{번호}" 번호입니다.
/// 정복자와 핵심 패시브 짝은 poe2wiki(Heroic Tragedy·Undying Hate 문서) 기준입니다.
/// 한글 이름: 정복자는 게임 번역(tools/poe2/korean_items.json의 "메드베드의 영웅담"·"울라만의 응시" 같은 아이템 이름과
/// poe2db(kr) 주얼 문구), 핵심 패시브는 poe2db(kr) 무궁한 주얼 문서 표기입니다.
/// </summary>
public sealed record Conqueror2(string Name, string Korean, string KeystoneId, string KeystoneKorean);

/// <summary>
/// PoE 2 군단 주얼 한 종류. 시드 범위·문구는 poe2wiki, 한글 이름은 poe2db(kr) 기준입니다.
/// PoE 2는 시드별 변환표가 공개되지 않아서 시드는 표시용으로만 씁니다.
/// 그림은 poe2db 이미지 서버(게임 자산 이름 그대로)를 씁니다. 공식 web.poecdn.com에는 죽지 않는 증오 그림이 없습니다.
/// </summary>
public sealed record TimelessJewel2(
    string Name,
    string Korean,
    // LegionPassives id 앞부분 (kalguur, abyss)
    string Faction,
    int MinSeed,
    int MaxSeed,
    string ImagePath,
    // 작은 패시브도 바뀌는지 (죽지 않는 증오만 작은 패시브를 공물로 바꿈)
    bool ChangesSmall,
    Conqueror2[] Conquerors)
{
    public string ImageUrl => $"https://cdn.poe2db.tw/image/Art/2DItems/Jewels/{ImagePath}.webp";
}

public static class TimelessJewels2
{
    public static readonly TimelessJewel2[] All =
    [
        new("Heroic Tragedy", "영웅적인 비극", "kalguur", 100, 8000, "ExpeditionJewel", false,
            [new("Vorana", "보라나", "1", "검은 낫의 교육"), new("Medved", "메드베드", "2", "원의 가르침"), new("Olroth", "올로스", "3", "기사의 신조")]),
        new("Undying Hate", "죽지 않는 증오", "abyss", 79, 30977, "Uniques/UndyingHatred", true,
            [new("Amanamu", "아마나무", "1", "육체의 희생"), new("Kulemak", "쿨레막", "2", "충성의 희생"), new("Kurgal", "쿠르갈", "3", "정신의 희생"),
             new("Tecrod", "테크로드", "4", "피의 희생"), new("Ulaman", "울라만", "5", "시야의 희생")]),
    ];
}

/// <summary>
/// PoE 2 트리 노드 (timeless2-tree.json). K: S 소켓, K 핵심, N 주요, n 작은 노드.
/// G·O: 그룹 번호와 궤도 반지름, N·S: 영어 이름·설명(핵심·주요만), A: 능력치 노드(+5 아무 능력치)
/// Kn·Ks: 한글 이름·설명 (tools/poe2/korean_tree.json, 없으면 영어)
/// </summary>
public sealed record Tree2Node(int I, double X, double Y, string K, int G, double O, string? N, string[]? S, int? A,
    string? Kn = null, string[]? Ks = null)
{
    public bool IsSocket => K == "S";
    public bool IsKeystone => K == "K";
    public bool IsNotable => K == "N";
    public bool IsSmall => K == "n";
    public bool IsAttribute => A == 1;
    public string Display => Kn ?? N ?? (IsAttribute ? "능력치" : "작은 패시브");
    public string[]? Stats => Ks ?? S;
}

/// <summary>군단 주얼이 바꿔 넣는 패시브. N·S: 영어 이름·설명, K·Ks: 한글 이름·설명 (tools/poe2/korean_legion.json)</summary>
public sealed record LegionPassive2(string N, string[] S, string? K = null, string[]? Ks = null)
{
    public string Name => K ?? N;
    public string[] Stats => Ks ?? S;
}

public sealed record LegionFaction2(Dictionary<string, LegionPassive2> Keystones, LegionPassive2[] Notables,
    LegionPassive2? Small, LegionPassive2? Attribute);

public sealed record Tree2Data(string TreeVersion, Dictionary<string, double[]> Groups, Tree2Node[] Nodes,
    int[] Sockets, int[][] Edges, Dictionary<string, LegionFaction2> Legion);

/// <summary>PoE 2 패시브 트리와 반경 계산 (tools/build_timeless2_tree.py로 만든 데이터)</summary>
public sealed class Timeless2Tree
{
    // PoB-PoE2 Data.lua: 매우 넓은 반경 1500 × PassiveTreeJewelDistanceMultiplier 0.84 (1.0에서 반경 30% 감소, 그전은 1.2)
    public const double Radius = 1260;

    public Tree2Data Data { get; }
    public IReadOnlyDictionary<int, Tree2Node> Nodes { get; }
    public IReadOnlyList<Tree2Node> Sockets { get; }

    Timeless2Tree(Tree2Data data)
    {
        Data = data;
        Nodes = data.Nodes.ToDictionary(n => n.I);
        Sockets = data.Sockets.Select(id => Nodes[id]).ToArray();
    }

    public static async Task<Timeless2Tree?> LoadAsync(HttpClient http)
    {
        try
        {
            var data = await http.GetFromJsonAsync<Tree2Data>("data/timeless2-tree.json",
                new JsonSerializerOptions(JsonSerializerDefaults.Web));
            return data is null ? null : new Timeless2Tree(data);
        }
        catch (Exception e)
        {
            Console.Error.WriteLine(e);
            return null;
        }
    }

    /// <summary>반경 안의 노드 (소켓 제외, PoB처럼 중심 거리로 판정)</summary>
    public IEnumerable<Tree2Node> InRadius(Tree2Node socket) =>
        Data.Nodes.Where(n => !n.IsSocket
            && (n.X - socket.X) * (n.X - socket.X) + (n.Y - socket.Y) * (n.Y - socket.Y) <= Radius * Radius);
}
