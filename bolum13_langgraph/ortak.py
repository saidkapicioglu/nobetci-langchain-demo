"""Bölüm 13 demolarının ortak ayarları: model ve araçlar (kursun react.py dosyası).

Kurstan farkımız:
  ChatOpenAI(model="gpt-4o-mini") -> ChatOllama(model="qwen3:4b"), yerel ve ücretsiz
"""

import os

from dotenv import load_dotenv

load_dotenv()
os.environ["LANGSMITH_PROJECT"] = "langgraph"

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langchain_tavily import TavilySearch

MODEL = os.getenv("MODEL", "qwen3:4b")


@tool
def triple(num: float) -> float:
    """
    param num: a number to triple
    returns: the triple of the input number
    """
    return float(num) * 3


# Kursta max_results=1; eğitmen 97. derste "artırırsan ek arama azalır" diyor
tools = [TavilySearch(max_results=3), triple]


def llm():
    # num_ctx: Ollama'nın varsayılan context'i (4096 token) Tavily sonucuyla doluyor ve
    # en baştaki mesajlar (soru dahil) sessizce kırpılıyor. İlk denemede model sorunun
    # "triple it" kısmını hiç görmedi. Bölüm 10'daki gibi büyütüyoruz.
    return ChatOllama(
        model=MODEL,
        temperature=0,
        reasoning=MODEL.startswith("qwen3") or None,
        num_ctx=16384,
    )


def mesaji_yazdir(dugum: str, mesaj) -> None:
    """Bir node'un state'e eklediği mesajı tek satırda okunur şekilde yazdır."""
    if isinstance(mesaj, AIMessage) and mesaj.tool_calls:
        for tc in mesaj.tool_calls:
            print(f"  ▶ {dugum:<13} LLM araç istedi: {tc['name']}({tc['args']})")
    elif isinstance(mesaj, ToolMessage):
        metin = str(mesaj.content).replace("\n", " ")
        print(f"  ▶ {dugum:<13} {mesaj.name} sonucu: {metin[:110]}...")
    else:
        print(f"  ▶ {dugum:<13} LLM cevap yazdı (araç istemedi) -> END")
