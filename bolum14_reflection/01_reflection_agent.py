"""Bölüm 14: Reflection agent (99–103. dersler). Kursun chains.py + main.py dosyaları tek dosyada.

LLM bir metin yazıyor, aynı LLM başka bir system prompt'la onu eleştiriyor,
eleştiriye göre yeniden yazıyor. LLM'e code review yaptırmak gibi.

  generate (yaz) --> reflect (eleştir) --> generate --> ... --> END

Kurstan farkımız: ChatOpenAI -> ChatOllama (qwen3:4b); tur sayısı ayarlanabilir;
her adım geldikçe yazdırılıyor (stream).

Çalıştır (1 eleştiri turu, ~2-3 dk):  uv run bolum14_reflection/01_reflection_agent.py
Tur sayısı:  TUR=2 uv run bolum14_reflection/01_reflection_agent.py
Kendi metnin:  uv run bolum14_reflection/01_reflection_agent.py "Bu duyuruyu daha etkili yap: ..."
"""

import os
import sys
import time
from typing import Annotated, TypedDict

from dotenv import load_dotenv

load_dotenv()
os.environ["LANGSMITH_PROJECT"] = "reflection-agent"

from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

MODEL = os.getenv("MODEL", "qwen3:4b")
# Kursta 3 tur. qwen3:4b ile denemede 2. turdan sonra taslak hiç değişmedi; 1 tur yetiyor
TUR = int(os.getenv("TUR", "1"))  # kaç eleştiri turu (kursta 3: len(messages) > 6)

GIRDI = (
    sys.argv[1]
    if len(sys.argv) > 1
    else """Bu tweet'i daha iyi hale getir:
"Ekip olarak LangChain eğitimini bitirdik. Artık şirket dokümanlarına soru soran
bir asistan prototipimiz var. Tamamen yerel çalışıyor, veri dışarı çıkmıyor. Detaylar yakında." """
)

# --- chains.py: aynı model, iki farklı rol (iki system prompt) ---
DIL = " Always answer in the same language as the user's original post."
reflection_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a viral twitter influencer grading a tweet. Generate critique and recommendations for the user's tweet."
            " Always provide detailed recommendations, including requests for length, virality, style, etc."
            + DIL,
        ),
        MessagesPlaceholder(variable_name="messages"),
    ]
)
generation_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a twitter techie influencer assistant tasked with writing excellent twitter posts."
            " Generate the best twitter post possible for the user's request."
            " If the user provides critique, respond with a revised version of your previous attempts."
            " Output only the tweet." + DIL,
        ),
        MessagesPlaceholder(variable_name="messages"),
    ]
)
llm = ChatOllama(
    model=MODEL, temperature=0, reasoning=MODEL.startswith("qwen3") or None
)
generate_chain = generation_prompt | llm
reflect_chain = reflection_prompt | llm


# --- main.py: graf ---
class MessageGraph(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]  # reducer: sona ekle


GENERATE, REFLECT = "generate", "reflect"


def generation_node(state: MessageGraph):
    return {"messages": [generate_chain.invoke({"messages": state["messages"]})]}


def reflection_node(state: MessageGraph):
    res = reflect_chain.invoke({"messages": state["messages"]})
    # KRİTİK HİLE: eleştiriyi HumanMessage olarak ekle. Yazan LLM, eleştiriyi
    # kullanıcıdan gelmiş gibi görür; konuşma doğal bir "düzelt" sohbetine döner.
    return {"messages": [HumanMessage(content=res.content)]}


def should_continue(state: MessageGraph):
    # 1 kullanıcı mesajı + (TUR+1) taslak + TUR eleştiri. Kursta: len > 6 (TUR=3)
    if len(state["messages"]) >= 2 * (TUR + 1):
        return END
    return REFLECT


builder = StateGraph(state_schema=MessageGraph)
builder.add_node(GENERATE, generation_node)
builder.add_node(REFLECT, reflection_node)
builder.add_edge(START, GENERATE)
builder.add_conditional_edges(GENERATE, should_continue, [REFLECT, END])
builder.add_edge(REFLECT, GENERATE)
graph = builder.compile()

if __name__ == "__main__":
    print(graph.get_graph().draw_mermaid())
    print(f"Model: {MODEL} | eleştiri turu: {TUR} | LLM çağrısı: {2 * TUR + 1}\n")
    print(f"Girdi:\n{GIRDI}\n")

    basla = time.perf_counter()
    taslak = elestiri = 0
    son = None
    for adim in graph.stream(
        {"messages": [HumanMessage(content=GIRDI)]}, stream_mode="updates"
    ):
        for dugum, guncelleme in adim.items():
            metin = guncelleme["messages"][-1].content.strip()
            gecen = time.perf_counter() - basla
            if dugum == GENERATE:
                taslak += 1
                son = metin
                print(f"── Taslak {taslak} ({gecen:.0f}. sn) ──\n{metin}\n")
            else:
                elestiri += 1
                kisa = metin if len(metin) < 600 else metin[:600] + " [...]"
                print(f"── Eleştiri {elestiri} ({gecen:.0f}. sn) ──\n{kisa}\n")

    print(f"══ Son hali ══\n{son}")
    print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")
