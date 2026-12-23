"""Bölüm 15, Demo 2: Reflexion agent, tam graf (104–111. dersler).

  draft (cevap + eleştiri + sorgular) -> execute_tools (Tavily, paralel) -> revise (+ kaynaklar)
        revise --tur bitmediyse--> execute_tools ...      revise --bitti--> END

Reflection'dan farkı: Eleştiri dış veriyle (web araması) düzeltiliyor ve kaynak gösteriliyor.
Ek kontrol (kursta yok): Cevaptaki kaynakların kaçı aramada gerçekten bulundu? (uydurma URL)

Çalıştır (1 revizyon, ~3-5 dk):  uv run bolum15_reflexion/02_reflexion_agent.py
Revizyon sayısı:  REVIZYON=2 uv run bolum15_reflexion/02_reflexion_agent.py
Başka soru:  uv run bolum15_reflexion/02_reflexion_agent.py "What is LangGraph used for?"
"""

import os
import re
import sys
import time

from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from ortak import (
    MODEL,
    ReviseAnswer,
    execute_tools,
    first_responder,
    kelime,
    revisor,
)

SORU = (
    sys.argv[1]
    if len(sys.argv) > 1
    else "Write about AI-Powered SOC / autonomous soc problem domain, list startups that do that and raised capital."
)
# Kursta MAX_ITERATIONS=2 ve "> 2" kontrolü 3 revizyon çıkarıyordu (eğitmen 111. derste kabul ediyor).
# Biz sayıyı doğrudan "kaç revizyon" olarak tutuyoruz.
REVIZYON = int(os.getenv("REVIZYON", "1"))
yollar = []  # her LLM çağrısında function calling mi, yedek yol mu kullanıldı


def draft_node(state: MessagesState):
    mesaj, yol = first_responder({"messages": state["messages"]})
    yollar.append(yol)
    return {"messages": [mesaj]}


def revise_node(state: MessagesState):
    mesaj, yol = revisor({"messages": state["messages"]})
    yollar.append(yol)
    return {"messages": [mesaj]}


def event_loop(state: MessagesState) -> str:
    arama_turu = sum(isinstance(m, ToolMessage) for m in state["messages"])
    return END if arama_turu >= REVIZYON else "execute_tools"


builder = StateGraph(MessagesState)
builder.add_node("draft", draft_node)
builder.add_node("execute_tools", execute_tools)
builder.add_node("revise", revise_node)
builder.add_edge(START, "draft")
builder.add_edge("draft", "execute_tools")
builder.add_edge("execute_tools", "revise")
builder.add_conditional_edges("revise", event_loop, ["execute_tools", END])
graph = builder.compile()

URL = re.compile(r"https?://[^\s\"'\]\)>,]+")

if __name__ == "__main__":
    print(graph.get_graph().draw_mermaid())
    print(f"Soru: {SORU}\nModel: {MODEL} | revizyon: {REVIZYON}\n")

    basla = time.perf_counter()
    bulunan_urller = set()
    son = None
    for adim in graph.stream(
        {"messages": [HumanMessage(content=SORU)]},
        {"recursion_limit": 4 + 2 * REVIZYON},  # sonsuz döngü güvenliği
        stream_mode="updates",
    ):
        for dugum, guncelleme in adim.items():
            gecen = time.perf_counter() - basla
            for m in guncelleme["messages"]:
                if isinstance(m, ToolMessage):
                    urller = URL.findall(str(m.content))
                    bulunan_urller.update(u.rstrip(".") for u in urller)
                    print(f"[arama, {gecen:.0f}. sn] {len(urller)} sonuç URL'si:")
                    for u in urller:
                        print(f"   {u}")
                    print()
                    continue
                args = m.tool_calls[0]["args"]
                son = args
                baslik = "draft" if dugum == "draft" else "revizyon"
                print(
                    f"[{baslik}, {gecen:.0f}. sn, {yollar[-1]}] cevap: {kelime(args['answer'])} kelime"
                )
                print(f"   eksik: {args['reflection']['missing'][:200]}")
                print(f"   fazla: {args['reflection']['superfluous'][:200]}")
                print(f"   sorgular: {args['search_queries']}")
                if "references" in args:
                    print(f"   kaynaklar: {len(args['references'])}")
                print()

    print(f"══ Nihai cevap ══\n{son['answer']}\n")
    if "references" in son:
        print("══ Kaynak kontrolü (aramada gerçekten bulundu mu?) ══")
        gercek = 0
        for r in son["references"]:
            urller = URL.findall(r)
            bulundu = any(u.rstrip(".") in bulunan_urller for u in urller)
            gercek += bulundu
            print(f"  {'✓' if bulundu else '✗ uydurma olabilir'}  {r}")
        print(f"  {gercek}/{len(son['references'])} kaynak aramadan geldi")
    print(f"\nLLM çağrıları: {yollar}")
    print(f"süre: {time.perf_counter() - basla:.1f} sn")
