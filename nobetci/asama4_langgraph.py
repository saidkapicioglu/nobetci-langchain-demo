"""Aşama 4: LangGraph. Akışı biz çiziyoruz; rollback'ten önce durup onay alıyor.

Çalıştır:  uv run nobetci/asama4_langgraph.py
"""

import sys
from typing import Literal, TypedDict
from uuid import uuid4

from langchain_core.runnables import chain
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from pydantic import BaseModel

from araclar import onceki_surum, rollback_yap
from asama3_rag import dedektif
from ortak import SORU, agenti_izle, calistir, llm
from runbook import RUNBOOKLAR, runbook_ara


# STATE: adımların ortak defteri. Her adım okur, kendi bulduğunu ekler
class Durum(TypedDict, total=False):
    soru: str
    bulgu: str
    runbook: str
    servis: str
    hedef_surum: str | None  # doluysa rollback için onay istenecek
    onay: bool
    yeni_loglar: str
    cevap: str


# Modelden düz metin değil, bu alanları dolu bir nesne istiyoruz (C#'taki DTO gibi)
class Karar(BaseModel):
    ilk_adim: str
    rollback_gerekli: bool
    servis: Literal[
        "odeme-api", "siparis-api", "bildirim-api"
    ]  # enum gibi: başka değer yazamaz


KARAR_PROMPTU = """Nöbetçi developer'a yardım ediyorsun. Soruya, bulguya ve runbook'a bakıp şu alanları doldur:
- ilk_adim: runbook'taki "Ne yapılır" listesinin 1. maddesi, aynen
- rollback_gerekli: 1. madde rollback istiyorsa ve şartı bulguya uyuyorsa true, diğer durumlarda false
- servis: sorunlu servis

SORU: {soru}
BULGU: {bulgu}

{runbook}"""


# NODE'LAR: her biri normal bir fonksiyon. State'i alır, değişen alanları döndürür
def incele(durum: Durum) -> Durum:
    if "bulgu" in durum:  # 6. aşama bu adımı önceden yaptı, defterde hazır
        return {}
    print("[incele] Loglar ve deploy'lar kontrol ediliyor (2. aşamadaki agent)")
    bulgu = agenti_izle(dedektif, durum["soru"])
    print(f"[bulgu]  {bulgu}")
    return {"bulgu": bulgu}


def runbook_bul(durum: Durum) -> Durum:
    if "runbook" in durum:
        return {}
    # 3. aşamadaki arama. En yakın parçanın geldiği dokümanın tamamını okuyoruz
    kaynak = runbook_ara(durum["bulgu"])[0].metadata["kaynak"]
    print(f"[arama]  Runbook bulundu: {kaynak}")
    return {"runbook": (RUNBOOKLAR / kaynak).read_text(encoding="utf-8")}


def karar_ver(durum: Durum) -> Durum:
    print("[karar]  Model runbook'u okuyor: rollback gerekiyor mu?")
    model = llm(dusun=False).with_structured_output(Karar, method="json_schema")
    karar = model.invoke(KARAR_PROMPTU.format(**durum))
    print(f"         | Runbook'un ilk adımı: {karar.ilk_adim}")
    print(
        f"         | Rollback: {'gerekli' if karar.rollback_gerekli else 'gerekmiyor'}"
    )
    # Hangi sürüme dönüleceğini modele sormuyoruz, deploy kaydından okuyoruz
    hedef = onceki_surum(karar.servis) if karar.rollback_gerekli else None
    if karar.rollback_gerekli and not hedef:
        print("         | Ama deploy kaydında dönülecek eski sürüm yok")
    return {"servis": karar.servis, "hedef_surum": hedef}


def onay_al(durum: Durum) -> Durum:
    # interrupt: graf burada durur, state saklanır. Cevap gelince değeri buraya döner
    onay = interrupt(f"{durum['servis']} {durum['hedef_surum']} sürümüne dönsün mü?")
    return {"onay": onay}


def geri_al(durum: Durum) -> Durum:
    print(
        f"[rollback] {durum['servis']} {durum['hedef_surum']} sürümüne alındı (sahte)"
    )
    return {"yeni_loglar": rollback_yap(durum["servis"], durum["hedef_surum"])}


def raporla(durum: Durum) -> Durum:
    # Burada model yok: her adımın yapay zekâ olması gerekmiyor
    if durum.get("onay"):
        cevap = f"Onayınla {durum['servis']} {durum['hedef_surum']} sürümüne alındı. Yeni loglar:\n{durum['yeni_loglar']}"
    elif durum["hedef_surum"]:
        adimlar = durum["runbook"].split("## Ne yapılır\n")[-1].split("\n\n")[0]
        cevap = f"Onay vermedin, sisteme dokunmadım. Runbook'un adımları:\n{adimlar}"
    else:
        baslik = durum["runbook"].splitlines()[0].removeprefix("# ")
        cevap = f"Rollback yapılmadı, sisteme dokunmadım.\n{durum['bulgu']}\nEn yakın doküman: {baslik}"
    return {"cevap": cevap}


# GRAF: kutuları ekle, okları çiz
g = StateGraph(Durum)
for adim in (incele, runbook_bul, karar_ver, onay_al, geri_al, raporla):
    g.add_node(adim)

g.add_edge(START, "incele")
g.add_edge("incele", "runbook_bul")
g.add_edge("runbook_bul", "karar_ver")
# Koşullu ok: hangi yoldan gidileceğine bizim if'imiz karar verir
g.add_conditional_edges(
    "karar_ver",
    lambda d: "onay_al" if d["hedef_surum"] else "raporla",
    ["onay_al", "raporla"],
)
g.add_conditional_edges(
    "onay_al", lambda d: "geri_al" if d["onay"] else "raporla", ["geri_al", "raporla"]
)
g.add_edge("geri_al", "raporla")
g.add_edge("raporla", END)
graf = g.compile(checkpointer=InMemorySaver())  # state'i saklar, durup devam edebilelim


def grafi_calistir(graf, soru: str) -> Durum:
    """Grafı başlat; onay için durursa insana sor, cevabıyla devam ettir."""
    ayar = {"configurable": {"thread_id": str(uuid4())}}  # bu olayın numarası
    durum = graf.invoke({"soru": soru}, ayar)
    if "__interrupt__" in durum:
        print(
            f"[durdu]  Graf bekliyor, state saklandı. Sıradaki: {graf.get_state(ayar).next[0]}"
        )
        print(f"[onay]   {durum['__interrupt__'][0].value} (e/h)")
        onay = input().strip().lower() in ("e", "evet")  # başka her cevap: hayır
        print(f"[sen]    {'Onayladın' if onay else 'Onaylamadın'}")
        durum = graf.invoke(Command(resume=onay), ayar)  # kaldığı yerden devam
    return durum


@chain  # LangSmith'te durmadan önceki ve sonraki kısım tek kayıtta görünsün
def nobetci(soru: str) -> str:
    return grafi_calistir(graf, soru)["cevap"]


if __name__ == "__main__":
    calistir(nobetci.invoke, sys.argv[1] if len(sys.argv) > 1 else SORU)
