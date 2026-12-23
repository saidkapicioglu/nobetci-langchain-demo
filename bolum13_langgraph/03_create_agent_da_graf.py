"""Bölüm 13, Demo 3: create_agent aslında hazır bir LangGraph grafı (98. ders).

Bölüm 3'te iş ilanı agent'ını create_agent ile yazmıştık; farkında olmadan LangGraph kullanıyorduk.
Model çağrısı yok, sonuç anında.

Çalıştır:  uv run bolum13_langgraph/03_create_agent_da_graf.py
"""

from langchain.agents import create_agent
from ortak import llm, tools

agent = create_agent(llm(), tools=tools)

print(f"create_agent'ın döndürdüğü tip: {type(agent).__name__}")
print(f"  modül: {type(agent).__module__}\n")
print("Grafın şekli (02'deki agent_reason ⇄ act ile aynı: model ⇄ tools):")
print(agent.get_graph().draw_mermaid())
print("Node'lar:", [n for n in agent.get_graph().nodes])
