"""Bölüm 15, Demo 1: Sadece ilk taslak (responder), grafsız (107. ders).

Pydantic şema = LLM'in çıktı sözleşmesi. Tek çağrıda üç şey geliyor:
cevap, kendi cevabının eleştirisi (eksik / fazla) ve iyileştirme için arama sorguları.

Çalıştır (~1 dk):  uv run bolum15_reflexion/01_ilk_taslak.py
Başka soru:  uv run bolum15_reflexion/01_ilk_taslak.py "What is LangGraph used for?"
"""

import sys
import time

from langchain_core.messages import HumanMessage
from ortak import MODEL, AnswerQuestion, first_responder, kelime

SORU = (
    sys.argv[1]
    if len(sys.argv) > 1
    else "Write about AI-Powered SOC / autonomous soc problem domain, list startups that do that and raised capital."
)

print(f"Soru: {SORU}\nModel: {MODEL}\n")
basla = time.perf_counter()
mesaj, yol = first_responder({"messages": [HumanMessage(content=SORU)]})
taslak = AnswerQuestion(**mesaj.tool_calls[0]["args"])  # kursta: PydanticToolsParser

print(f"Yol: {yol}  ({time.perf_counter() - basla:.0f} sn)\n")
print(f"── answer ({kelime(taslak.answer)} kelime) ──\n{taslak.answer}\n")
print(f"── reflection.missing (eksik) ──\n{taslak.reflection.missing}\n")
print(f"── reflection.superfluous (fazla) ──\n{taslak.reflection.superfluous}\n")
print("── search_queries ──")
for s in taslak.search_queries:
    print(f"  - {s}")
