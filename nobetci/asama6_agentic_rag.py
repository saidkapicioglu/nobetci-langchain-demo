"""Aşama 6: Agentic RAG. Nöbetçi bulduğu dokümanı sorguluyor, işe yaramıyorsa web'e bakıyor.

Çalıştır:  uv run nobetci/asama6_agentic_rag.py
Runbook'u olan soruyla:  uv run nobetci/asama6_agentic_rag.py "Ödeme servisi (odeme-api) 5 dakikadır 500 hatası dönüyor. Ne yapayım?"
"""

import re
import sys

from langchain_core.runnables import chain
from langchain_tavily import TavilySearch
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from araclar import hata_mesaji
from asama4_langgraph import grafi_calistir, incele, runbook_bul
from asama5_reflexion import RaporDurumu, cevap_metni, sor
from asama5_reflexion import g as onceki_graf
from ortak import calistir

# Runbook'larımızda cevabı OLMAYAN bir sorun
SORU = "Bildirim servisi (bildirim-api) 5 dakikadır 500 hatası dönüyor. Ne yapayım?"


# 5. aşamanın defterine iki yeni alan
class WebDurumu(RaporDurumu, total=False):
    ilgili: bool
    sonuclar: list[dict]


class Hakem(BaseModel):
    hata: str
    belirti: str
    ayni_sorun: bool


class Oneri(BaseModel):
    neden: str
    kontrol: str
    cozum: str
    onlem: str


HAKEM = """Bir hata ile bir runbook'un aynı soruna ait olup olmadığına bakıyorsun. Şu alanları doldur:
- hata: bulgudaki hata mesajı, aynen
- belirti: runbook'un Belirti bölümü, aynen
- ayni_sorun: hata mesajı belirtide anlatılan sorunsa true, başka bir sistemin sorunuysa false"""

DANISMAN = """Nöbetçi developer'a yardım ediyorsun. Web sonuçlarını oku, Türkçe yaz:
- neden: hatanın nedeni, tek kısa cümle
- kontrol: sorunu doğrulamak için hangi değere bakılacağı
- cozum: hatayı hemen durduran ayar değişikliği
- onlem: sorunun tekrar etmemesi için yapılacak iş
Her alan bir developer'a söylenen, emir kipinde, tek kısa Türkçe cümle olsun."""


def hakem(durum: WebDurumu) -> WebDurumu:
    print("[hakem]  Bu runbook gerçekten bu hatayı mı anlatıyor?")
    karar = sor(Hakem, HAKEM, f"BULGU: {durum['bulgu']}\n\n{durum['runbook']}")
    print(f"         | Hata: {karar['hata']}")
    print(f"         | {durum['runbook'].splitlines()[0].removeprefix('# ')}")
    if karar["ayni_sorun"]:
        print("[hakem]  İlgili, runbook ile devam")
    else:
        print("[hakem]  İlgisiz, runbook elendi")
    return {"ilgili": karar["ayni_sorun"]}


def temizle(metin: str) -> str:
    """Bu metin internete gidecek: servis adı, sürüm ve saat dışarı çıkmasın."""
    ic_bilgi = r"\S*-(?:api|db)\S*|\bv\d+\.\d+\.\d+\b|\b\d{2}:\d{2}:\d{2}\b"
    return " ".join(re.sub(ic_bilgi, "", metin).split())


def web_ara(durum: WebDurumu) -> WebDurumu:
    mesaj = hata_mesaji(durum["soru"])
    if not mesaj:
        print("[web]    Logda aranacak bir hata mesajı yok")
        return {"sonuclar": []}
    sorgu = temizle(mesaj)  # hata mesajını Google'a yapıştırmak gibi
    print(f"[web]    Tavily'de aranıyor: {sorgu}")
    try:
        sonuclar = TavilySearch(max_results=3).invoke({"query": sorgu})["results"]
    except Exception as hata:  # internet yoksa demo çökmesin, dürüstçe söylesin
        print(f"         | Web'e ulaşılamadı ({type(hata).__name__})")
        sonuclar = []
    for s in sonuclar:
        print(f"         | {s['title']} ({s['url']})")
    return {"sonuclar": sonuclar}


def web_cevapla(durum: WebDurumu) -> WebDurumu:
    giris = "Bu sorun için runbook'umuz yok, sisteme dokunmadım."
    if not durum["sonuclar"]:
        return {
            "cevap": f"{giris}\n{durum['bulgu']}\nWeb'den de bir öneri bulamadım, elle bakman gerekiyor."
        }
    print("[model]  Web sonuçlarını okuyup öneri yazıyor...")
    metin = "\n\n".join(f"{s['title']}\n{s['content']}" for s in durum["sonuclar"])
    o = sor(Oneri, DANISMAN, f"HATA: {durum['bulgu']}\n\nWEB SONUÇLARI\n{metin}")
    adimlar = f"1. {o['kontrol']}\n2. {o['cozum']}\n3. {o['onlem']}"
    # Kaynakları model yazmıyor, arama sonucundan biz ekliyoruz: uydurma adres olamaz
    kaynaklar = "\n".join(f"- {s['url']}" for s in durum["sonuclar"])
    return {
        "cevap": f"{giris}\nNeden: {o['neden']}\n\n"
        f"Web'den öneri (ekip onaylı değil, uygulamadan önce kontrol et):\n{adimlar}\n\nKaynaklar:\n{kaynaklar}"
    }


# GRAF: 5. aşamanın grafı tek bir kutu. Önüne hakemi, yanına web yolunu ekledik
g = StateGraph(WebDurumu)
g.add_node(incele)
g.add_node(runbook_bul)
g.add_node(hakem)
g.add_node("runbook_yolu", onceki_graf.compile())
g.add_node(web_ara)
g.add_node(web_cevapla)
g.add_edge(START, "incele")
g.add_edge("incele", "runbook_bul")
g.add_edge("runbook_bul", "hakem")
g.add_conditional_edges(
    "hakem",
    lambda d: "runbook_yolu" if d["ilgili"] else "web_ara",
    ["runbook_yolu", "web_ara"],
)
g.add_edge("web_ara", "web_cevapla")
g.add_edge("runbook_yolu", END)
g.add_edge("web_cevapla", END)
graf = g.compile(checkpointer=InMemorySaver())


@chain
def nobetci(soru: str) -> str:
    return cevap_metni(grafi_calistir(graf, soru))


if __name__ == "__main__":
    calistir(nobetci.invoke, sys.argv[1] if len(sys.argv) > 1 else SORU)
