"""Bölüm 3 demolarının ortak ayarları: model, LangSmith projesi, mesajları yazdırma."""

import os

from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()
# Bu bölümün trace'leri LangSmith'te hello-world'den ayrı projede dursun
os.environ["LANGSMITH_PROJECT"] = "search-agent"

# Kursta ChatOpenAI(model="gpt-5"); bizde yerel ve tool calling destekleyen model
MODEL = "qwen3:4b"


def llm() -> ChatOllama:
    """Agent'ın akıl yürütme motoru (reasoning engine)."""
    return ChatOllama(
        model=MODEL,
        temperature=0,
        # qwen3:4b her zaman "düşünüyor"; True ile düşünme metni cevaptan ayrılır
        # (additional_kwargs["reasoning_content"]), .content sadece cevabı içerir
        reasoning=True,
        num_ctx=16384,  # arama sonuçları uzun; varsayılan bağlam penceresi yetmiyor
    )


def mesajlari_yazdir(result: dict) -> None:
    """Agent sonucundaki mesajları sırayla yazdırır: agent'ın düşünme süreci."""
    for i, m in enumerate(result["messages"], 1):
        tur = type(m).__name__
        if getattr(m, "tool_calls", None):
            for tc in m.tool_calls:
                print(
                    f"[{i}] {tur:<12}  -> araç çağır: {tc['name']}({_args(tc['args'])})"
                )
        elif tur == "ToolMessage":
            print(f"[{i}] {tur:<12}  <- {m.name}: {_kisalt(str(m.content))}")
        else:
            print(f"[{i}] {tur:<12}  {m.content}")


def _args(args: dict) -> str:
    return ", ".join(f"{k}={v!r}" for k, v in args.items())


def _kisalt(metin: str, n: int = 160) -> str:
    metin = " ".join(metin.split())
    return metin if len(metin) <= n else metin[:n] + " ..."
