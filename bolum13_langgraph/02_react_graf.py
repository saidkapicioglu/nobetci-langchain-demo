"""Bölüm 13, Demo 2: ReAct agent'ı açık bir LangGraph grafı olarak (94–97. dersler).

Bölüm 4-6'daki while döngüsünün aynısı; fark: döngü artık çizilebilen bir graf.
  agent_reason (LLM düşünür) --araç istedi--> act (araç çalışır) --> agent_reason ...
  agent_reason --araç istemedi--> END

Çalıştır:  uv run bolum13_langgraph/02_react_graf.py
Başka soru: uv run bolum13_langgraph/02_react_graf.py "What is the population of Ankara? Triple it."
Grafın resmi: bolum13_langgraph/02_react_graf.png (her çalıştırmada yeniden çizilir)
"""

import sys
import time
from pathlib import Path

from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from ortak import MODEL, llm, mesaji_yazdir, tools

SORU = (
    sys.argv[1]
    if len(sys.argv) > 1
    else "What is the temperature in Tokyo? List it and then triple it"
)
# Kursun prompt'u sadece ilk cümle. qwen3:4b ilk denemede çarpmayı kendisi yapıp triple'ı atladı
# (18.2 x 3 = 54.6, tek tur). Döngünün tamamı görünsün diye ikinci cümleyi ekledik.
SYSTEM_MESSAGE = (
    "You are a helpful assistant that can use tools to answer questions."
    " Never do arithmetic yourself: always use the triple tool to triple a number."
)
AGENT_REASON, ACT = "agent_reason", "act"

model = llm().bind_tools(tools)


# NODE 1 (kursta nodes.py): LLM, şimdiye kadarki bütün mesajlara bakıp karar verir
def run_agent_reasoning(state: MessagesState) -> dict:
    response = model.invoke(
        [{"role": "system", "content": SYSTEM_MESSAGE}, *state["messages"]]
    )
    return {"messages": [response]}  # MessagesState: liste üzerine yazılmaz, eklenir


# NODE 2: hazır ToolNode, son mesajdaki tool_calls'ı çalıştırır
tool_node = ToolNode(tools)


# CONDITIONAL EDGE: "LLM araç istedi mi?"
def should_continue(state: MessagesState) -> str:
    return ACT if state["messages"][-1].tool_calls else END


flow = StateGraph(MessagesState)
flow.add_node(AGENT_REASON, run_agent_reasoning)
flow.add_node(ACT, tool_node)
flow.add_edge(START, AGENT_REASON)  # kursta: set_entry_point(AGENT_REASON)
flow.add_conditional_edges(AGENT_REASON, should_continue, {END: END, ACT: ACT})
flow.add_edge(ACT, AGENT_REASON)  # DÖNGÜ: araçtan sonra tekrar düşün
app = flow.compile()

print("Grafın şekli:")
print(app.get_graph().draw_mermaid())

# PNG: kurstaki gibi draw_mermaid_png. Mermaid metni mermaid.ink servisine gidip resim olarak döner
# (internet gerekir; giden şey sadece grafın şekli, soru ya da veri değil).
PNG = Path(__file__).with_suffix(".png")
try:
    app.get_graph().draw_mermaid_png(output_file_path=str(PNG))
    print(f"Grafın resmi kaydedildi: {PNG}\n")
except Exception as hata:  # internet yoksa demo yine çalışsın
    print(f"PNG çizilemedi ({type(hata).__name__}); mermaid metni yukarıda.\n")

print(f"Soru: {SORU}  (model: {MODEL})\n")
print("Node node akış:")

basla = time.perf_counter()
son_mesaj = None
# stream_mode="updates": her adımda hangi node'un state'e ne eklediğini verir
for adim in app.stream(
    {"messages": [HumanMessage(content=SORU)]}, stream_mode="updates"
):
    for dugum, guncelleme in adim.items():
        for mesaj in guncelleme["messages"]:
            mesaji_yazdir(dugum, mesaj)
            son_mesaj = mesaj

print(f"\nCevap:\n{son_mesaj.content}")
print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")
