"""Demo 19.2 (Ders 146-147): Alt ajan (subagent) ve context izolasyonu.

Ana ajanın web aracı yok. Tek bir alt ajan var: "arastirmaci" (Tavily ile arama yapar).
Ana ajan işi task aracıyla devrediyor; alt ajan kendi temiz context'inde aramaları yapıp
ana ajana sadece kısa bir özet döndürüyor. Ham arama sonuçları ana ajanın context'ine girmiyor.

.NET'çe: Ana ajan bir orchestrator; alt ajan, kendi scope'unda çalışıp sadece DTO döndüren
bir servis. Claude Code'daki subagent'lar da aynı fikir.

Çıktının sonunda: alt ajanın okuduğu karakter sayısı vs ana ajana dönen karakter sayısı.

Çalıştır (~3-6 dk):  uv run bolum19_deep_agents/02_alt_ajan.py
"""

import sys

from deepagents import create_deep_agent
from langchain_tavily import TavilySearch
from ortak import MODEL, akisi_yazdir, llm

SORU = (
    sys.argv[1]
    if len(sys.argv) > 1
    else "LangGraph'ın en son sürümü hangisi ve öne çıkan yeniliği ne?"
)

arastirmaci = {
    "name": "arastirmaci",
    "description": "Web'de güncel bilgi arar ve kısa bir özet döndürür.",
    "system_prompt": (
        "You are a research assistant. Search the web with tavily_search, then reply "
        "with a summary of at most 5 sentences including source URLs. Answer in Turkish."
    ),
    "tools": [TavilySearch(max_results=2)],
}

agent = create_deep_agent(
    model=llm(),
    subagents=[arastirmaci],
    system_prompt=(
        "You have no web access yourself. If the question needs current information, "
        "delegate it with the task tool to the 'arastirmaci' subagent, then answer the "
        "user briefly in Turkish using its summary."
    ),
)
print(f"Model: {MODEL}\nSoru: {SORU}\n")

ist = akisi_yazdir(agent, {"messages": [{"role": "user", "content": SORU}]})

print("\nContext izolasyonu:")
print(f"  Alt ajanın okuduğu araç çıktıları : {ist['alt_ajan_okudu']:>6} karakter")
print(f"  Ana ajana dönen (task sonucu)     : {ist['ana_ajana_dondu']:>6} karakter")
