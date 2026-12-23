"""Aşama 7: MCP. Araçlar Nöbetçi'nin içinden çıktı, ortak bir sunucuya taşındı.

Önce sunucu (ayrı terminal):  uv run nobetci/mcp_sunucu.py
Sonra Nöbetçi:                uv run nobetci/asama7_mcp.py
Aynı sunucuya C# ile bağlan:  dotnet run nobetci/pano.cs
"""

import asyncio
import socket
import sys
import warnings

from langchain_core._api.beta_decorator import LangChainBetaWarning

warnings.filterwarnings("ignore", category=LangChainBetaWarning)

from fastmcp import Client
from langchain.agents import create_agent
from langchain.mcp import MCPAdapter
from langchain_core.runnables import chain
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

import araclar
from asama3_rag import DEDEKTIF_TALIMATI
from asama4_langgraph import grafi_calistir
from asama5_reflexion import cevap_metni
from asama6_agentic_rag import WebDurumu
from asama6_agentic_rag import g as onceki_graf
from ortak import SORU, adimi_yazdir, calistir, llm

URL = "http://127.0.0.1:8020/mcp"  # Nöbetçi'nin araçlar hakkında bildiği tek şey


async def _agent_ile_incele(soru: str) -> str:
    async with MCPAdapter(URL) as sunucu:
        # Araç listesini biz yazmıyoruz, sunucuya soruyoruz
        liste = await sunucu.list_tools()
        print(f"[mcp]    Sunucunun araçları: {', '.join(a.name for a in liste)}")
        dedektif = create_agent(
            model=llm(),
            tools=[
                a for a in liste if a.name != "runbook_ara"
            ],  # onu kodumuz çağıracak
            system_prompt=DEDEKTIF_TALIMATI,
        )
        girdi = {"messages": [("human", soru)]}
        async for adim in dedektif.astream(girdi, stream_mode="updates"):
            for guncelleme in adim.values():
                for mesaj in guncelleme["messages"]:
                    adimi_yazdir(mesaj)
    return mesaj.text


async def _cagir(arac: str, girdi: dict) -> str:
    async with Client(URL) as sunucu:
        return (await sunucu.call_tool(arac, girdi)).data


def mcp_cagir(arac: str, **girdi) -> str:
    """Bir aracı modelsiz, doğrudan kodumuzdan çağırır."""
    return asyncio.run(_cagir(arac, girdi))


# Kodun geri kalanı da logları dosyadan değil sunucudan okusun
# (.NET'te DI kaydında LocalLogReader yerine HttpLogReader vermek gibi)
araclar.log_oku = lambda servis: mcp_cagir("log_ara", servis=servis)
araclar.deploy_oku = lambda servis: mcp_cagir("son_deploylar", servis=servis)


def incele(durum: WebDurumu) -> WebDurumu:
    print(f"[mcp]    Bağlanılıyor: {URL}")
    bulgu = asyncio.run(_agent_ile_incele(durum["soru"]))
    print(f"[bulgu]  {bulgu}")
    return {"bulgu": bulgu}


def runbook_bul(durum: WebDurumu) -> WebDurumu:
    runbook = mcp_cagir("runbook_ara", sorun=durum["bulgu"])
    print(f"[arama]  Sunucudan geldi: {runbook.splitlines()[0].removeprefix('# ')}")
    return {"runbook": runbook}


# GRAF: iki okuma adımı sunucuya bağlandı, geri kalan her şey 6. aşamanın grafı
g = StateGraph(WebDurumu)
g.add_node(incele)
g.add_node(runbook_bul)
g.add_node("onceki_asamalar", onceki_graf.compile())
g.add_edge(START, "incele")
g.add_edge("incele", "runbook_bul")
g.add_edge("runbook_bul", "onceki_asamalar")
g.add_edge("onceki_asamalar", END)
graf = g.compile(checkpointer=InMemorySaver())


@chain
def nobetci(soru: str) -> str:
    return cevap_metni(grafi_calistir(graf, soru))


def sunucu_acik_mi() -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", 8020)) == 0


if __name__ == "__main__":
    if not sunucu_acik_mi():
        sys.exit(
            "Araç sunucusu kapalı. Başka bir terminalde: uv run nobetci/mcp_sunucu.py"
        )
    calistir(nobetci.invoke, sys.argv[1] if len(sys.argv) > 1 else SORU)
