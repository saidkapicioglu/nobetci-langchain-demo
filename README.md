# Nöbetçi

**LangChain'den MCP'ye: tek bir demo, yedi adım.**

Gece nöbetindesin, telefon çaldı: *"Ödeme servisi 5 dakikadır 500 dönüyor. Ne yapayım?"*

Bu depoda aynı soruyu yedi kez soruyoruz. Nöbetçi ilk aşamada sadece bir LLM çağrısı. Her aşamada bir eksiği kapanıyor; sonunda loglara bakan, ekibin dokümanını okuyan, kritik adımda onay isteyen ve olay raporu yazan bir asistana dönüşüyor.

- **Yerel:** Model kendi bilgisayarında çalışıyor (Ollama). Demoların çoğu için API anahtarı gerekmiyor.
- **Sahte veri:** Loglar, deploy kayıtları, runbook'lar ve rollback uydurma. Hiçbir gerçek sisteme dokunmuyor.
- **.NET bilenler için:** Koddaki açıklamalar Türkçe ve yer yer .NET karşılıklarıyla yazıldı. Python bilmen şart değil.

| Aşama | Konu | Kapattığı eksik |
|---|---|---|
| 1 | LangChain | Modelle konuşabilelim |
| 2 | Agent ve araçlar | Loglara kendisi baksın |
| 3 | RAG | Ekibin dokümanlarını bilsin |
| 4 | LangGraph | Akışı biz çizelim, kritik adımda onay alsın |
| 5 | Reflection / Reflexion | Yazdığı raporu kanıtla denetlesin |
| 6 | Agentic RAG | Bulduğu dokümanı sorgulasın, yetmezse web'e baksın |
| 7 | MCP | Araçlarını başka uygulamalar da kullansın |

## İçindekiler

- [Kurmadan bak](#kurmadan-bak)
- [Kurulum](#kurulum)
- [Demoyu çalıştır](#demoyu-çalıştır)
- [Aşamalar](#aşamalar)
- [Cihazına göre ayarla](#cihazına-göre-ayarla)
- [Konu demoları](#konu-demoları)
- [Sorun giderme](#sorun-giderme)
- [Bilinen sınırlar](#bilinen-sınırlar)

---

## Kurmadan bak

Model, anahtar ve ek paket gerekmez. Python 3.12 ya da üstü yeterli:

```bash
git clone https://github.com/saidkapicioglu/nobetci-langchain-demo.git
cd nobetci-langchain-demo
python3 nobetci/site/sunucu.py
```

Windows'ta son satır `python nobetci/site/sunucu.py`.

http://localhost:8010 adresini aç, bir aşama seç ve **Kayıttan oynat**'a bas. Daha önce alınmış gerçek bir çalıştırma ekranda oynar. **Çalıştır** düğmesi için aşağıdaki kurulum gerekir.

---

## Kurulum

### 1. Gerekenler

| Araç | Ne için? | Zorunlu mu? |
|---|---|---|
| [Git](https://git-scm.com/downloads) | Depoyu indirmek | Evet |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | Python'u ve paketleri kurar (NuGet + SDK yöneticisi gibi) | Evet |
| [Ollama](https://ollama.com/download) | Modeli kendi bilgisayarında çalıştırır | Evet |
| [Tavily](https://tavily.com) anahtarı | Web araması | Sadece 6. aşama ve bazı konu demoları |
| [LangSmith](https://smith.langchain.com) anahtarı | Çalıştırmaları adım adım izlemek | Hayır |
| [.NET 10 SDK](https://dotnet.microsoft.com/download) | 7. aşamadaki C# uygulaması | Hayır |

Python'u ayrıca kurmana gerek yok, `uv` uygun sürümü kendisi indirir.

**macOS** (Homebrew ile)

```bash
brew install uv
```

Ollama'yı [indirme sayfasından](https://ollama.com/download) kur ve uygulamayı aç.

**Windows** (PowerShell)

```powershell
winget install --id=astral-sh.uv -e
```

Ollama'yı [indirme sayfasından](https://ollama.com/download) kur ve uygulamayı aç.

**Linux**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
curl -fsSL https://ollama.com/install.sh | sh
```

Kurulumdan sonra terminali kapatıp yeniden aç.

### 2. Depoyu indir, paketleri kur

```bash
git clone https://github.com/saidkapicioglu/nobetci-langchain-demo.git
cd nobetci-langchain-demo
uv sync
```

`uv sync`, `uv.lock` dosyasındaki sürümleri `.venv` klasörüne kurar. .NET'teki `dotnet restore` gibi.

### 3. Modelleri indir

```bash
ollama pull qwen3:4b
ollama pull embeddinggemma
```

| Model | Boyut | Ne yapıyor? |
|---|---|---|
| `qwen3:4b` | 2,5 GB | Cevapları yazan model |
| `embeddinggemma` | 621 MB | Metni sayılara çevirir, 3. aşamadan itibaren gerekir |

### 4. Ayar dosyasını oluştur

macOS / Linux:

```bash
cp .env.example .env
```

Windows (PowerShell):

```powershell
Copy-Item .env.example .env
```

1-5. aşamalar ve 7. aşama anahtarsız çalışır, dosyayı olduğu gibi bırakabilirsin. Web araması için `TAVILY_API_KEY` satırını doldur.

> **Dikkat:** Anahtarlarını yalnızca `.env` dosyasına yaz. Bu dosya `.gitignore` içinde, git'e girmez.

---

## Demoyu çalıştır

### Siteden (önerilen)

```bash
uv run nobetci/site/sunucu.py
```

Tarayıcıda http://localhost:8010 adresini aç.

- **Çalıştır:** Aşamayı gerçekten çalıştırır. Soruyu değiştirebilirsin.
- **Kayıttan oynat:** Önceden alınmış gerçek bir çalıştırmayı hızlıca oynatır.
- Şemada o an çalışan kutu yanar, altta ilgili kod, yanda terminal çıktısı görünür.
- 4. aşamadan itibaren Nöbetçi durup sorar: **Onayla** ya da **Reddet**.

### Terminalden

```bash
uv run nobetci/asama1_langchain.py
uv run nobetci/asama2_agent.py
uv run nobetci/asama3_rag.py
uv run nobetci/asama4_langgraph.py
uv run nobetci/asama5_reflexion.py
uv run nobetci/asama6_agentic_rag.py
```

Kendi sorunu tırnak içinde ekleyebilirsin. Verilerde üç sahte servis var: `odeme-api`, `siparis-api`, `bildirim-api`.

```bash
uv run nobetci/asama2_agent.py "siparis-api'de bir sorun var mı?"
```

7. aşama iki terminal ister. Önce araç sunucusu:

```bash
uv run nobetci/mcp_sunucu.py
```

Sonra ikinci terminalde Nöbetçi ya da aynı sunucuya bağlanan C# uygulaması:

```bash
uv run nobetci/asama7_mcp.py
```

```bash
dotnet run nobetci/pano.cs
```

Siteden çalıştırırsan sunucu kendiliğinden açılır.

---

## Aşamalar

Bütün konuların dayandığı fikir: LLM, metin alıp metin dönen bir method.

```csharp
string Llm(string metin);
```

Log okuyamaz, kod çalıştıramaz, önceki çağrıyı hatırlamaz. Geri kalan her şey, bu methodun etrafına yazdığımız normal kod.

Süreler Apple M3 Pro, 18 GB bellek ve `qwen3:4b` ile alındı. Sende farklı olur.

### 1. LangChain · [`asama1_langchain.py`](nobetci/asama1_langchain.py) · 25-40 sn

`prompt | model | parser`. Üç parça birbirine bağlı, birinin çıktısı sonrakinin girdisi (LINQ zinciri gibi). Cevap mantıklı ama genel: "Logları kontrol edin." Çünkü sistemi görmüyor.

### 2. Agent · [`asama2_agent.py`](nobetci/asama2_agent.py) · 25-40 sn

Modele iki araç veriyoruz: `log_ara` ve `son_deploylar`. Model aracı çalıştırmaz, sadece **ister**; çalıştıran bizim kodumuzdur. Sonuç modele geri gider, model başka araç istemeyince döngü biter.

### 3. RAG · [`asama3_rag.py`](nobetci/asama3_rag.py), [`runbook.py`](nobetci/runbook.py) · 60-90 sn

Runbook, bir sorun çıkınca izlenecek adımların yazılı olduğu dokümandır. Nöbetçi soruna anlamca en yakın parçaları bulup cevabı oradan yazar. 2. aşamada "havuzu büyütün" diyordu; ekibin runbook'u ise bunu yasaklıyor.

Aramayı tek başına denemek için (LLM çalışmaz, hızlıdır):

```bash
uv run nobetci/runbook.py "eski sürüme nasıl dönerim"
```

### 4. LangGraph · [`asama4_langgraph.py`](nobetci/asama4_langgraph.py) · 35-45 sn

Akışı model değil biz çiziyoruz (state machine ya da saga gibi). Graf, rollback'ten önce durup insana sorar, cevap gelince kaldığı yerden devam eder. `geri_al` kutusuna giden tek ok `onay_al`'dan gelir; onaysız rollback'e giden bir yol yoktur.

### 5. Reflection / Reflexion · [`asama5_reflexion.py`](nobetci/asama5_reflexion.py) · 45-60 sn

Nöbetçi olay raporunu yazar, loglarla karşılaştırır, hatasını bulup düzeltir. Kanıt satırını model bulur, raporda geçip geçmediğini kod kontrol eder. En fazla üç tur döner.

### 6. Agentic RAG · [`asama6_agentic_rag.py`](nobetci/asama6_agentic_rag.py) · 65-80 sn · Tavily anahtarı ister

Bu aşamada soru değişir: runbook'u olmayan bir sorun. Vektör araması her zaman bir doküman getirir, doğru olmasa bile. Hakem adımı "bu gerçekten bizim sorunumuz mu?" diye bakar, değilse web'de arar ve öneriyi kaynağıyla yazar.

### 7. MCP · [`asama7_mcp.py`](nobetci/asama7_mcp.py), [`mcp_sunucu.py`](nobetci/mcp_sunucu.py), [`pano.cs`](nobetci/pano.cs) · 50-90 sn

Araçlar Nöbetçi'nin içinden çıkıp ortak bir sunucuya taşınır. Aynı sunucuya, yapay zekâ kullanmayan bir C# uygulaması da bağlanır. Rollback bilerek paylaşılmaz: sunucu yalnızca okur.

### Graflar

LangGraph bu resimleri kodun kendisinden çizdi. Kesikli oklar koşulludur.

| 4. aşama | 5. aşama | 6. aşama |
|:---:|:---:|:---:|
| <img src="gorseller/graf_asama4.png" alt="4. aşama: incele, runbook_bul, karar_ver, onay_al, geri_al, raporla" height="380"> | <img src="gorseller/graf_asama5.png" alt="5. aşama: olay, rapor_yaz, denetle ve geri dönen ok" height="300"> | <img src="gorseller/graf_asama6.png" alt="6. aşama: incele, runbook_bul, hakem, sonra runbook_yolu ya da web_ara ve web_cevapla" height="380"> |

---

## Cihazına göre ayarla

**Başka bir yerel model.** Model adını `MODEL` ortam değişkeniyle verebilirsin.

macOS / Linux:

```bash
MODEL=gemma3:270m uv run nobetci/asama1_langchain.py
```

Windows (PowerShell):

```powershell
$env:MODEL = "gemma3:270m"
uv run nobetci/asama1_langchain.py
```

Modeli önce `ollama pull` ile indir. Dikkat edilecekler:

- 2. aşamadan itibaren modelin **araç çağırmayı** (tool calling) desteklemesi gerekir. `gemma3:270m` (291 MB) yalnızca 1. aşama için uygun, cevabı da çok zayıf.
- Talimatlar `qwen3:4b` ile denenerek yazıldı. Model değişince cevap kalitesini yeniden kontrol et.

**Bulut modeli.** Bilgisayarın yetmiyorsa [`nobetci/ortak.py`](nobetci/ortak.py) içindeki `llm()` ve [`asama1_langchain.py`](nobetci/asama1_langchain.py) içindeki `model` yerine başka bir sağlayıcının LangChain sınıfını koyabilirsin. `langchain-openai` ve `langchain-google-genai` paketleri kurulu geliyor, anahtarı `.env` dosyasına eklemen gerekir. Bu yol denenmedi; talimatlarda küçük düzeltmeler gerekebilir. Bulut modelinde yazdıkların sağlayıcıya gider.

**Port.** 8010 doluysa:

```bash
PORT=8011 uv run nobetci/site/sunucu.py
```

PowerShell'de önce `$env:PORT = "8011"` yaz.

**LangSmith.** Her adımı görmek istersen `.env` içinde `LANGSMITH_TRACING=true` yap ve anahtarını ekle. Hesabın ABD dışındaki bir bölgedeyse `LANGSMITH_ENDPOINT` değerini de değiştir.

### Hangi veri dışarı çıkıyor?

| Servis | Ne zaman? | Ne gider? |
|---|---|---|
| Ollama | Her zaman | Hiçbir şey, model bilgisayarında |
| Tavily | 6. aşama, web arayan konu demoları | Arama metni. 6. aşamada servis adı, sürüm ve saat silinir |
| LangSmith | Sadece sen açarsan | Sorular, araç sonuçları ve cevaplar |

---

## Konu demoları

Her konuyu tek başına gösteren küçük örnekler. Klasör numaraları, bu çalışmaya kaynak olan kursun bölüm numaraları.

| Klasör | Konu | Ek gereken |
|---|---|---|
| [`bolum3_search_agent`](bolum3_search_agent) | İlk agent, web araması, tipli çıktı | Tavily (01 hariç) |
| [`bolum4_6_agents_under_the_hood`](bolum4_6_agents_under_the_hood) | Agent döngüsünü elle yazmak | |
| [`bolum9_rag`](bolum9_rag) | Parçalama, embedding, RAG zinciri | Önce `01_ingestion.py` |
| [`bolum10_doc_helper`](bolum10_doc_helper) | LangChain dokümanına soru soran asistan (Streamlit) | Tavily, önce `01_ingestion.py` |
| [`bolum11_prompt`](bolum11_prompt) | Zero-shot, few-shot, system prompt | |
| [`bolum13_langgraph`](bolum13_langgraph) | State, node, edge, insan onayı | Tavily (01 hariç) |
| [`bolum14_reflection`](bolum14_reflection) | Yaz, eleştir, düzelt | |
| [`bolum15_reflexion`](bolum15_reflexion) | Web araması ve kaynakla düzeltme | Tavily |
| [`bolum16_agentic_rag`](bolum16_agentic_rag) | Corrective RAG, Adaptive RAG | Bölüm 10'un deposu, Tavily |
| [`bolum18_mcp`](bolum18_mcp) | MCP sunucusu ve istemcileri | Bölüm 10'un deposu |
| [`bolum19_deep_agents`](bolum19_deep_agents) | Planlama, alt ajan, skill | 02 için Tavily |

Her dosyanın başında ne gösterdiği, nasıl çalıştırılacağı ve yaklaşık süresi yazar:

```bash
uv run bolum13_langgraph/01_graf_temelleri.py
```

Bölüm 10, 16 ve 18 aynı vektör deposunu kullanır. Depoyu bir kez oluştur:

```bash
SAYFA=20 uv run bolum10_doc_helper/01_ingestion.py
```

PowerShell'de önce `$env:SAYFA = "20"` yaz. `SAYFA` vermezsen bütün Python dokümanı indirilir; daha uzun sürer ve daha çok Tavily kredisi harcar (yaklaşık 5 sayfa 1 kredi).

---

## Klasör yapısı

```text
nobetci/
  asama1_...py – asama7_...py   Yedi aşama, her biri tek başına çalışır
  araclar.py                    Log ve deploy araçları
  runbook.py                    Doküman arama (embedding)
  mcp_sunucu.py, pano.cs        Ortak araç sunucusu ve C# istemcisi
  ortak.py                      Ayarlar
  veri/                         Sahte loglar, deploy'lar, runbook'lar
  site/                         Demo sitesi ve kayıtlı çalıştırmalar
bolum*/                         Konu demoları
```

---

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| `Connection refused` ya da sitede "Ollama kapalı" | Ollama uygulamasını aç ya da ayrı bir terminalde `ollama serve` çalıştır |
| `model "qwen3:4b" not found` | `ollama pull qwen3:4b` |
| `Address already in use` | Site ya da araç sunucusu zaten açık. Eskisini kapat ya da `PORT` ile başka port ver |
| Cevap dakikalarca gelmiyor | Aynı anda iki demo çalıştırma. Belleği dolduran uygulamaları kapat |
| 6. aşama "Web'e ulaşılamadı" diyor | `.env` içindeki `TAVILY_API_KEY` boş ya da internet yok |
| `Araç sunucusu kapalı` (7. aşama) | Önce `uv run nobetci/mcp_sunucu.py` |
| `Önce ingestion'ı çalıştır` / `Depo yok` | O bölümün ya da Bölüm 10'un `01_ingestion.py` dosyasını çalıştır |
| Cevap kayıttakinden farklı | Normal. Model her seferinde biraz farklı yazabilir |

---

## Bilinen sınırlar

Bu bir öğrenme demosu, üretim için hazır değil.

- Küçük model inandırıcı ama yanlış cevap verebilir. Kritik adımda insan onayı bu yüzden var.
- 5. aşamadaki denetim yalnızca düzelme saatine ve ayar değerlerine bakar, raporun tamamını doğrulamaz.
- 6. aşamadaki temizlik bilinen kalıpları siler. Gerçek loglarla kullanmadan önce genişletilmeli.
- MCP sunucusunda giriş ve yetki kontrolü yok, bu yüzden yalnızca `127.0.0.1` üzerinden açılır. Ağa açma.
- Graf state'i bellekte tutulur, program kapanınca kaybolur.
- Kodlar macOS'ta yazılıp çalıştırıldı. Windows ve Linux'ta denenmedi; sorun görürsen issue açabilirsin.

## Kaynaklar

- [LangChain](https://docs.langchain.com/oss/python/langchain/overview) ve [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) dokümanları
- [Model Context Protocol](https://modelcontextprotocol.io) ve [C# SDK'sı](https://github.com/modelcontextprotocol/csharp-sdk)
- Makaleler: [Reflexion](https://arxiv.org/abs/2303.11366), [Corrective RAG](https://arxiv.org/abs/2401.15884), [Self-RAG](https://arxiv.org/abs/2310.11511), [Adaptive-RAG](https://arxiv.org/abs/2403.14403)
- `bolum*` klasörleri, Eden Marco'nun Udemy'deki LangChain ve LangGraph kursu izlenirken yazıldı; örneklerin bir kısmı kurstaki kodun yerel modele uyarlanmış halidir. Bu depo kursun resmî deposu değildir.
