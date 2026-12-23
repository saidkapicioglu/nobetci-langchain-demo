"""Demo 1 (Ders 19–20): İlk agent = LLM + araç.

Araç sahte: her zaman "Tokyo weather is sunny" döner. Amaç interneti değil,
agent'ın nasıl karar verdiğini göstermek.
Gösterilecek: 4 mesaj -> Human, AI (araç çağrısı), Tool (araç sonucu), AI (cevap).

Çalıştır:  uv run bolum3_search_agent/01_ilk_agent.py
"""

import sys
import time

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.messages import HumanMessage
from ortak import llm, mesajlari_yazdir


@tool
def search(query: str) -> str:
    """
    Tool that searches over internet
    Args:
        query: The query to search for
    Returns:
        The search result
    """
    print(f"   [araç çalıştı] search(query={query!r})")
    return "Tokyo weather is sunny"


agent = create_agent(model=llm(), tools=[search])


def main():
    soru = sys.argv[1] if len(sys.argv) > 1 else "What is the weather in Tokyo?"
    basla = time.perf_counter()
    result = agent.invoke({"messages": [HumanMessage(content=soru)]})
    print()
    mesajlari_yazdir(result)
    print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")


if __name__ == "__main__":
    main()
