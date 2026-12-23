"""Demo 3 (Ders 21, adım 2): Best practice — vendor'ın hazır aracı.

Kendi wrapper'ımız yerine Tavily ekibinin yazdığı TavilySearch aracı.
Gösterilecek: araç adı artık "tavily_search"; LLM, bizim hiç tanımlamadığımız
parametreleri (include_domains, search_depth...) kendisi kullanabiliyor.
Demo 2'nin çıktısıyla yan yana karşılaştır.

Çalıştır:  uv run bolum3_search_agent/03_tavily_hazir_tool.py
"""

import sys
import time

from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langchain_tavily import TavilySearch
from ortak import llm, mesajlari_yazdir

SORU = (
    "search for 3 job postings for an ai engineer using langchain "
    "in the bay area on linkedin and list their details"
)

agent = create_agent(model=llm(), tools=[TavilySearch()])


def main():
    soru = sys.argv[1] if len(sys.argv) > 1 else SORU
    basla = time.perf_counter()
    result = agent.invoke({"messages": [HumanMessage(content=soru)]})
    print()
    mesajlari_yazdir(result)
    print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")


if __name__ == "__main__":
    main()
