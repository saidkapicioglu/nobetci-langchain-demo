// Servis panosu: Nöbetçi'nin araç sunucusuna bağlanan bambaşka bir uygulama. Yapay zekâ yok, dil C#.
// Önce sunucu:  uv run nobetci/mcp_sunucu.py
// Çalıştır:     dotnet run nobetci/pano.cs
//
// Protokol görünsün diye düz HttpClient kullanıyor. Gerçek projede resmi C# SDK'sı var:
// https://github.com/modelcontextprotocol/csharp-sdk

#:property PublishAot=false

using System.Net.Http.Json;
using System.Text.Json.Nodes;

using var http = new HttpClient { BaseAddress = new Uri("http://127.0.0.1:8020/") };
http.DefaultRequestHeaders.Accept.ParseAdd("application/json, text/event-stream");

// 1) Sunucuya sor: hangi araçların var?
var liste = await Iste("tools/list", new JsonObject());
Console.WriteLine("[c#]     Sunucunun araçları:");
foreach (var arac in liste["tools"]!.AsArray())
    Console.WriteLine($"         | {arac!["name"]}: {arac["description"]}");

// 2) log_ara aracını üç servis için çağır, hataları say
var satirlar = new List<string>();
foreach (var servis in new[] { "odeme-api", "bildirim-api", "siparis-api" })
{
    Console.WriteLine($"[c#]     log_ara çağrılıyor: {servis}");
    var girdi = new JsonObject { ["name"] = "log_ara", ["arguments"] = new JsonObject { ["servis"] = servis } };
    var sonuc = await Iste("tools/call", girdi);
    var hata = sonuc["content"]![0]!["text"]!.ToString().Split('\n').Count(s => s.Contains(" ERROR "));
    satirlar.Add($"{(hata > 0 ? "🔴" : "🟢")} {servis}: {(hata > 0 ? $"{hata} hata" : "sorun yok")}");
}

Console.WriteLine("\nCEVAP\nSERVİS PANOSU (C#)");
satirlar.ForEach(Console.WriteLine);

// MCP'de her istek aynı kalıpta bir JSON: metot adı + parametreler (JSON-RPC)
async Task<JsonNode> Iste(string metot, JsonObject parametreler)
{
    var istek = new JsonObject { ["jsonrpc"] = "2.0", ["id"] = 1, ["method"] = metot, ["params"] = parametreler };
    var cevap = await http.PostAsJsonAsync("mcp", istek);
    return (await cevap.Content.ReadFromJsonAsync<JsonNode>())!["result"]!;
}
