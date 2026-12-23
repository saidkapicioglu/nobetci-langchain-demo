"""Aşama 5: Reflection / Reflexion. Nöbetçi olay raporunu yazıyor, denetliyor, düzeltiyor.

Çalıştır:  uv run nobetci/asama5_reflexion.py
"""

import re
import sys

from langchain_core.runnables import chain
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from araclar import oncesi_ve_sonrasi
from asama4_langgraph import Durum, grafi_calistir
from asama4_langgraph import g as olay_grafi
from ortak import SORU, calistir, llm

EN_FAZLA_TUR = 3  # model hiç beğenmezse sonsuza kadar dönmesin


# 4. aşamanın defterine dört yeni alan ekliyoruz (C#'ta kalıtım gibi)
class RaporDurumu(Durum, total=False):
    rapor: dict[str, str]
    kanitlar: dict[str, str]
    itirazlar: list[str]
    tur: int


class Rapor(BaseModel):
    baslik: str
    ne_oldu: str
    neden: str
    ne_yapildi: str
    onlem: str


class Kanitlar(BaseModel):
    bozuk_ayar: str
    dogru_ayar: str
    duzelme: str


YAZAR = """Kısa bir olay raporu yaz. Her alana Türkçe tek cümle:
- baslik: olayın adı
- ne_oldu: hangi hata, saat kaçta başladı, saat kaçta düzeldi
- neden: hangi sürümle hangi ayar kaçtan kaça düştü
- ne_yapildi: hangi sürüme dönüldü
- onlem: sorunsuz ayar değerinin yeni sürümlerde korunması için yapılacak iş"""

DENETCI = """Loglarda kanıt arıyorsun. Her soru için cevabı gösteren TEK satırı baştan sona aynen kopyala:
- bozuk_ayar: ROLLBACK ÖNCESİ bölümünde bir ayarın değerini (=) yazan satır
- dogru_ayar: ROLLBACK SONRASI bölümünde aynı ayarın değerini (=) yazan satır
- duzelme: ROLLBACK SONRASI bölümünde başarılı olan ilk müşteri işlemi"""

# Hangi kanıt raporun hangi alanında geçmeli, geçmiyorsa itiraz ne?
KONTROLLER = {
    "dogru_ayar": ("neden", "Sorunsuz eski sürümdeki ayar değeri yok"),
    "bozuk_ayar": ("neden", "Sorunlu yeni sürümdeki ayar değeri yok"),
    "duzelme": ("ne_oldu", "Servisin düzeldiği saat yok ya da yanlış"),
}


def sor(sema, sistem: str, metin: str) -> dict:
    model = llm(dusun=False).with_structured_output(sema, method="json_schema")
    return model.invoke([("system", sistem), ("human", metin)]).model_dump()


def deger(kanit: str) -> str:
    """Kanıt satırındaki asıl bilgi: ayar satırında '= sonrası' (10), diğerlerinde saat (14:09)."""
    ayar = re.search(r"=(\d+)", kanit)
    return ayar[1] if ayar else kanit[:5]


def geciyor(kanit: str, cumle: str) -> bool:
    # Hata mesajındaki "10/10" ayar değeri sayılmaz
    return bool(re.search(rf"(?<![\d/]){deger(kanit)}(?![\d/])", cumle))


def yon_ters(bozuk: str, cumle: str) -> bool:
    """Bozuk değer 10 ise "10'dan 50'ye" diyen rapor olayı ters anlatıyor demektir."""
    return bool(re.search(rf"\b{deger(bozuk)}['’]?[dt][ae]n\b", cumle))


def rapor_yaz(durum: RaporDurumu) -> RaporDurumu:
    tur = durum.get("tur", 0) + 1
    metin = f"OLAY\n{durum['bulgu']}\n{durum['servis']} {durum['hedef_surum']} sürümüne geri alındı."
    if durum.get(
        "itirazlar"
    ):  # ikinci turdan itibaren eleştiriyi ve kanıtları da görüyor
        k = durum["kanitlar"]
        metin += "\n\nÖNCEKİ RAPORA İTİRAZLAR\n" + "\n".join(durum["itirazlar"])
        metin += (
            f"\n\nKANITLAR\nÖnce, sorunsuz {durum['hedef_surum']}: {k.get('dogru_ayar')}\n"
            f"Sonra, sorunlu yeni sürüm: {k.get('bozuk_ayar')}\n"
            f"Rollback'ten sonra düzelme: {k.get('duzelme')}"
        )
    print(f"[yaz]    {tur}. taslak yazılıyor...")
    rapor = sor(Rapor, YAZAR, metin)
    for alan, cumle in rapor.items():
        print(f"         | {alan}: {cumle}")
    return {"rapor": rapor, "tur": tur}


def denetle(durum: RaporDurumu) -> RaporDurumu:
    print("[denetle] Rapor loglarla karşılaştırılıyor...")
    kayitlar = oncesi_ve_sonrasi(durum["servis"])
    # Kanıtı model arar, ama kayıtlarda birebir yoksa kabul etmeyiz (uydurma olabilir)
    kanitlar = durum.get("kanitlar") or {
        ad: satir
        for ad, satir in sor(Kanitlar, DENETCI, kayitlar).items()
        if satir in kayitlar.splitlines()
    }
    itirazlar = [
        f"{itiraz}. Kanıt: {kanitlar[ad]}"
        for ad, (alan, itiraz) in KONTROLLER.items()
        if ad in kanitlar and not geciyor(kanitlar[ad], durum["rapor"][alan])
    ]
    if {"dogru_ayar", "bozuk_ayar"} <= kanitlar.keys() and yon_ters(
        kanitlar["bozuk_ayar"], durum["rapor"]["neden"]
    ):
        once, sonra = deger(kanitlar["dogru_ayar"]), deger(kanitlar["bozuk_ayar"])
        itirazlar.append(
            f"Yön ters: değer {once} iken {sonra} oldu, rapor tersini yazıyor"
        )
    for itiraz in itirazlar:
        print(f"[itiraz] {itiraz}")
    if not itirazlar:
        print("[tamam]  İtiraz yok, rapor kabul edildi")
    return {"kanitlar": kanitlar, "itirazlar": itirazlar}


def rapor_gerekli_mi(durum: RaporDurumu) -> str:
    return "rapor_yaz" if durum.get("onay") else END  # işlem yapılmadıysa rapor da yok


def bir_tur_daha_mi(durum: RaporDurumu) -> str:
    return "rapor_yaz" if durum["itirazlar"] and durum["tur"] < EN_FAZLA_TUR else END


# GRAF: 4. aşamanın grafı burada tek bir kutu. Yeni olan, geri dönen ok: denetle -> rapor_yaz
g = StateGraph(RaporDurumu)
g.add_node("olay", olay_grafi.compile())
g.add_node(rapor_yaz)
g.add_node(denetle)
g.add_edge(START, "olay")
g.add_conditional_edges("olay", rapor_gerekli_mi, ["rapor_yaz", END])
g.add_edge("rapor_yaz", "denetle")
g.add_conditional_edges("denetle", bir_tur_daha_mi, ["rapor_yaz", END])
graf = g.compile(checkpointer=InMemorySaver())


def cevap_metni(durum: RaporDurumu) -> str:
    """Rapor yazıldıysa raporu, yazılmadıysa grafın cevabını döndürür."""
    if "rapor" not in durum:
        return durum["cevap"]
    r = durum["rapor"]
    uyari = "\n(Çözülemeyen itiraz var, elle kontrol et)" if durum["itirazlar"] else ""
    return (
        f"OLAY RAPORU: {r['baslik']}\nNe oldu: {r['ne_oldu']}\nNeden: {r['neden']}\n"
        f"Ne yapıldı: {r['ne_yapildi']}\nÖnlem: {r['onlem']}{uyari}"
    )


@chain
def nobetci(soru: str) -> str:
    return cevap_metni(grafi_calistir(graf, soru))


if __name__ == "__main__":
    calistir(nobetci.invoke, sys.argv[1] if len(sys.argv) > 1 else SORU)
