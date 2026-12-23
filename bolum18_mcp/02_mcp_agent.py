"""Demo 18.2 (Ders 138): LangChain agent'ına MCP araçları vermek.

MCPAdapter, MCP sunucusunun araçlarını LangChain aracına (BaseTool) çeviriyor.
Agent kodunda tek fark: tools=[...] listesini elle yazmak yerine sunucudan alıyoruz.
Sunucu başka bir ekibin, başka dilde yazılmış bir servis de olabilirdi; agent fark etmez.

Kursta GPT; biz qwen3:4b. Kurs langchain.mcp.MCPAdapter kullanıyor (LangChain'e gömülü,
beta). Eski yol langchain-mcp-adapters paketindeki MultiServerMCPClient'tı.

Çalıştır (~1-3 dk):  uv run bolum18_mcp/02_mcp_agent.py
Kendi sorun:        uv run bolum18_mcp/02_mcp_agent.py "LangGraph'ta interrupt nasıl kullanılır?"
"""

import asyncio
import os
import sys
import time
import warnings
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
os.environ["LANGSMITH_PROJECT"] = "mcp"
# MCPAdapter beta uyarısı. langchain_core kendi filtresini en öne eklediği için önce onu
# import edip sonra kategoriyle susturuyoruz.
from langchain_core._api.beta_decorator import LangChainBetaWarning

warnings.filterwarnings("ignore", category=LangChainBetaWarning)

from langchain.agents import create_agent
from langchain.mcp import MCPAdapter
from langchain_ollama import ChatOllama

SUNUCU = Path(__file__).with_name("dokuman_sunucusu.py")
MODEL = os.getenv("MODEL", "qwen3:4b")
SORU = sys.argv[1] if len(sys.argv) > 1 else "LangGraph'ta checkpointer ne işe yarar?"

SYSTEM_PROMPT = (
    "You answer questions about LangChain and LangGraph. "
    "Always search the documentation with dokuman_ara before answering, "
    "and cite the source URL you used. "
    "Answer in the same language as the user's question. Keep it under 5 sentences."
)


async def main():
    basla = time.perf_counter()
    async with MCPAdapter(SUNUCU) as adapter:
        tools = await adapter.list_tools()
        print("Sunucudan gelen araçlar (LangChain'e çevrildi):")
        for t in tools:
            print(f"   - {t.name}  ({type(t).__name__}, girdiler: {list(t.args)})")

        model = ChatOllama(model=MODEL, temperature=0, reasoning=True, num_ctx=16384)
        agent = create_agent(model, tools=tools, system_prompt=SYSTEM_PROMPT)
        print(f'\nSoru: "{SORU}"  (model: {MODEL})\n')
        sonuc = await agent.ainvoke({"messages": [{"role": "user", "content": SORU}]})

    for mesaj in sonuc["messages"]:
        if mesaj.type == "ai":
            for cagri in mesaj.tool_calls:
                print(f"   ▶ LLM istedi : {cagri['name']}({cagri['args']})")
        elif mesaj.type == "tool":
            print(
                f"   ◀ MCP döndü  : {mesaj.name} [{mesaj.status}] {' '.join(str(mesaj.content).split())[:110]}..."
            )

    print(f"\nCevap:\n{sonuc['messages'][-1].text}\n")
    print(f"süre: {time.perf_counter() - basla:.1f} sn")


if __name__ == "__main__":
    asyncio.run(main())
