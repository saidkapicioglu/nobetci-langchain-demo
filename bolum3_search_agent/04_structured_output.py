"""Demo 4 (Ders 22–23): Structured output — düz metin yerine tipli nesne.

Agent'ın sonucu bir Pydantic nesnesine (AgentResponse) dönüşür: cevap + kaynak URL'leri.
Bu nesne API'den JSON olarak dönülebilir, frontend'de render edilebilir.

Kursta (GPT-5) tek satır:
    agent = create_agent(model=llm, tools=tools, response_format=AgentResponse)
    result["structured_response"]  # -> AgentResponse

Yerel qwen3:4b ile bu yöntem güvenilir çalışmadı (5 farklı şekilde denendi):
  - ToolStrategy: Ollama tool_choice desteklemiyor; model şema aracını atlayıp düz
    metin yazdı (structured_response = None). System prompt eklenince de araç çağrısı
    yerine <AgentResponse> etiketli metin yazdı.
  - ProviderStrategy: Ollama çıktıyı baştan JSON'a kilitledi; model hiç arama yapamadı.
  - Cevabı sonradan with_structured_output ile şemaya dökmek: model ya sahte URL uydurdu
    (.../jobs/view/1234567890) ya da "answer" alanına kendi düşüncesini yazdı.
Bu yüzden burada nesneyi kodda kuruyoruz: answer = agent'ın cevabı,
sources = Tavily'nin döndürdüğü GERÇEK URL'ler (uydurma olamaz: grounding).

Çalıştır:  uv run bolum3_search_agent/04_structured_output.py
"""

import json
import sys
import time
from typing import List

from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_tavily import TavilySearch
from ortak import llm, mesajlari_yazdir
from pydantic import BaseModel, Field

SORU = (
    "search for 3 job postings for an ai engineer using langchain "
    "in the bay area on linkedin and list their details"
)


class Source(BaseModel):
    """Schema for a source used by the agent"""

    url: str = Field(description="The URL of the source")


class AgentResponse(BaseModel):
    """Schema for agent response with answer and sources"""

    answer: str = Field(description="The agent's answer to the query")
    sources: List[Source] = Field(
        default_factory=list, description="List of sources used to generate the answer"
    )


agent = create_agent(model=llm(), tools=[TavilySearch()])


def kaynaklar(result: dict) -> List[Source]:
    """Araç sonuçlarındaki gerçek URL'leri toplar (ToolMessage içeriği Tavily JSON'u)."""
    urls = []
    for m in result["messages"]:
        if isinstance(m, ToolMessage):
            try:
                veri = json.loads(m.content)
            except (TypeError, json.JSONDecodeError):
                continue
            urls += [r["url"] for r in veri.get("results", [])]
    return [Source(url=u) for u in dict.fromkeys(urls)]  # tekrarları at, sırayı koru


def main():
    soru = sys.argv[1] if len(sys.argv) > 1 else SORU
    basla = time.perf_counter()
    result = agent.invoke({"messages": [HumanMessage(content=soru)]})
    print()
    mesajlari_yazdir(result)

    cevap = AgentResponse(
        answer=result["messages"][-1].content, sources=kaynaklar(result)
    )
    print(f"\n{type(cevap).__name__} (API'den dönülecek JSON):")
    print(cevap.model_dump_json(indent=2))
    print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")


if __name__ == "__main__":
    main()
