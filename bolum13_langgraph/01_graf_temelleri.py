"""Bölüm 13, Demo 1: LangGraph'ın parçaları, LLM'siz (91. ders).

State, node, edge, conditional edge, döngü ve reducer tek ekranda. Sonuç anında gelir.

Çalıştır:  uv run bolum13_langgraph/01_graf_temelleri.py
Hedefi değiştir:  uv run bolum13_langgraph/01_graf_temelleri.py 5
Sonsuz döngü koruması (sınır 10 adım):  uv run bolum13_langgraph/01_graf_temelleri.py 30
"""

import operator
import sys
from typing import Annotated, TypedDict

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph

HEDEF = int(sys.argv[1]) if len(sys.argv) > 1 else 3
# Döngü sınırı (Bölüm 4-6'daki MAX_ITERATIONS'ın karşılığı). Varsayılan, eski sürümlerde 25'ti;
# langgraph 1.3.5'te 10007, yani fiilen sınırsız. Agent'larda sınırı kendimiz koymalıyız.
SINIR = 10


# STATE: bütün node'ların paylaştığı veri (.NET: saga / workflow instance verisi)
class Durum(TypedDict):
    sayac: int  # reducer yok: node ne dönerse üzerine yazılır
    log: Annotated[list[str], operator.add]  # reducer: yeni kayıtlar sona eklenir


# NODE: state alır, sadece DEĞİŞEN alanları döner
def artir(state: Durum) -> dict:
    yeni = state["sayac"] + 1
    return {"sayac": yeni, "log": [f"artir: {state['sayac']} -> {yeni}"]}


def bitir(state: Durum) -> dict:
    return {"log": [f"bitir: hedefe ({HEDEF}) ulaşıldı"]}


# CONDITIONAL EDGE: state'e bakıp sıradaki node'u seçer
# (ReAct'te bu kararı LLM'in cevabı veriyor: "araç istedi mi?")
def devam_mi(state: Durum) -> str:
    return "artir" if state["sayac"] < HEDEF else "bitir"


graf = StateGraph(Durum)
graf.add_node("artir", artir)
graf.add_node("bitir", bitir)
graf.add_edge(START, "artir")  # EDGE: sabit geçiş
graf.add_conditional_edges("artir", devam_mi, ["artir", "bitir"])  # DÖNGÜ burada
graf.add_edge("bitir", END)
app = graf.compile()

print("Grafın şekli (mermaid metni; mermaid.live'a yapıştırılırsa çizilir):")
print(app.get_graph().draw_mermaid())

print(f"Adım adım state (hedef = {HEDEF}, döngü sınırı = {SINIR} adım):")
try:
    for adim, durum in enumerate(
        app.stream(
            {"sayac": 0, "log": []},
            {"recursion_limit": SINIR},
            stream_mode="values",
        )
    ):
        log = durum["log"]
        if len(log) <= 4:
            print(f"  {adim}. sayac={durum['sayac']}  log={log}")
        else:  # uzun listede sadece son kaydı göster
            print(
                f"  {adim}. sayac={durum['sayac']}  log=[...{len(log)} kayıt, son: {log[-1]!r}]"
            )
except GraphRecursionError:
    print(
        f"\n  GraphRecursionError: Graf {SINIR} adımda bitmedi, LangGraph durdurdu.\n"
        "  Bu, Bölüm 4-6'daki MAX_ITERATIONS'ın hazır hali: sonsuz döngü koruması.\n"
        "  Dikkat: Varsayılan sınır bu sürümde 10007; production'da sınırı kendin ver:\n"
        '  app.invoke(girdi, {"recursion_limit": 25})'
    )
