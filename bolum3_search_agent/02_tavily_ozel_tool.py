"""Demo 2 (Ders 21, adım 1): Gerçek web araması — kendi yazdığımız araç.

Aracın içinde Tavily SDK'sını biz çağırıyoruz. TAVILY_API_KEY .env'den okunur.
Gösterilecek: LLM'in ürettiği arama sorguları (birden fazla olabilir: paralel tool call)
ve gerçek web sonuçlarına dayanan cevap.

Çalıştır:  uv run bolum3_search_agent/02_tavily_ozel_tool.py
           uv run bolum3_search_agent/02_tavily_ozel_tool.py "kendi sorun"
"""

import sys
import time

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.messages import HumanMessage
from ortak import llm, mesajlari_yazdir
from tavily import TavilyClient

tavily = TavilyClient()

SORU = (
    "search for 3 job postings for an ai engineer using langchain "
    "in the bay area on linkedin and list their details"
)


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
    return tavily.search(query=query)


agent = create_agent(model=llm(), tools=[search])


def main():
    soru = sys.argv[1] if len(sys.argv) > 1 else SORU
    basla = time.perf_counter()
    result = agent.invoke({"messages": [HumanMessage(content=soru)]})
    print()
    mesajlari_yazdir(result)
    print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")


if __name__ == "__main__":
    main()
