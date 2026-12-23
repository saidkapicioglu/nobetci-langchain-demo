"""Bölüm 18 (Ders 134): MCP sunucusu. Şirket dokümanlarını her AI aracına açmak.

Kursta: hands_on/docs.py (LangChain'in llms-full.txt dosyasını indirip anahtar kelimeyle arıyor).
Bizde: Bölüm 10'da hazırladığımız vektör deposu (1297 parça LangChain dokümanı).
Anlamla arama yapıyor, internet ve API anahtarı gerekmiyor.

Bu dosyayı kimse doğrudan "çalıştırmıyor". İstemci (01, 02, 03 demoları, Claude Code,
Cursor, MCP Inspector...) bu dosyayı alt süreç olarak başlatıp stdin/stdout üzerinden
JSON-RPC ile konuşuyor (stdio transport). HTTP ile açmak için: ... dokuman_sunucusu.py http

.NET'çe: Tek bir "plugin sözleşmesi". Sunucu bir kez yazılıyor, MCP konuşan her istemci
(hangi LLM, hangi framework olursa olsun) araçları keşfedip çağırabiliyor.

DİKKAT: stdio sunucusunda stdout'a print yazma; protokol bozulur. Log gerekirse stderr.
"""

import sys
from pathlib import Path

from fastmcp import FastMCP
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_ollama import OllamaEmbeddings

DEPO = Path(__file__).parent.parent / "bolum10_doc_helper" / "dokuman_deposu.json"
SAYFA_SINIRI = 4000  # küçük modelin context'i taşmasın diye (Bölüm 13 dersi)

if not DEPO.exists():
    raise SystemExit(
        f"Depo yok: {DEPO}. Önce: uv run bolum10_doc_helper/01_ingestion.py"
    )
depo = InMemoryVectorStore.load(
    str(DEPO), embedding=OllamaEmbeddings(model="embeddinggemma")
)

server = FastMCP(name="sirket-dokumanlari")


@server.tool
def dokuman_ara(sorgu: str, adet: int = 3) -> list[dict]:
    """Search the LangChain / LangGraph documentation by meaning.

    Returns the most relevant pages with their source URL, similarity score and a
    short preview. Use dokuman_oku with a returned source to read the page.
    """
    sonuclar = depo.similarity_search_with_score(sorgu, k=min(adet, 5))
    return [
        {
            "kaynak": doc.metadata.get("source", "?"),
            "skor": round(skor, 3),
            "ozet": " ".join(doc.page_content.split())[:300],
        }
        for doc, skor in sonuclar
    ]


@server.tool
def dokuman_oku(kaynak: str) -> str:
    """Read a documentation page using an exact source URL returned by dokuman_ara."""
    parcalar = [
        kayit["text"]
        for kayit in depo.store.values()
        if kayit["metadata"].get("source") == kaynak
    ]
    if not parcalar:
        return "Sayfa bulunamadı. Önce dokuman_ara ile geçerli bir kaynak bul."
    metin = "\n\n".join(parcalar)
    if len(metin) > SAYFA_SINIRI:
        metin = (
            metin[:SAYFA_SINIRI] + f"\n\n[... kısaltıldı, toplam {len(metin)} karakter]"
        )
    return metin


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "http":
        # Streamable HTTP: ekipteki herkes aynı sunucuya bağlanabilir (Ders 140)
        server.run(transport="http", host="127.0.0.1", port=8765, show_banner=False)
    else:
        # show_banner=False: FastMCP'nin stderr'e bastığı logo istemcinin ekranını kirletmesin
        server.run(transport="stdio", show_banner=False, log_level="WARNING")
