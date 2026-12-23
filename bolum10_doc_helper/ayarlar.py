"""Bölüm 10 (Dokümantasyon Asistanı) ortak ayarları.

Kurstan farkımız: OpenAI embedding + Pinecone yerine yerel embedding modeli +
InMemoryVectorStore (JSON dosyası); GPT yerine qwen3:4b. Dokümanı çekmek için
kurstaki gibi Tavily kullanılıyor (internete giden tek parça bu).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
os.environ["LANGSMITH_PROJECT"] = "documentation-helper"

from langchain_core.vectorstores import InMemoryVectorStore
from langchain_ollama import ChatOllama, OllamaEmbeddings

KLASOR = Path(__file__).parent
DEPO = KLASOR / "dokuman_deposu.json"  # kursta: Pinecone "langchain-docs" index'i

MODEL = os.getenv("MODEL", "qwen3:4b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "embeddinggemma")


def llm():
    return ChatOllama(
        model=MODEL,
        temperature=0,
        reasoning=MODEL.startswith("qwen3") or None,
        num_ctx=16384,
    )


def embeddings():
    return OllamaEmbeddings(model=EMBED_MODEL)


def depoyu_yukle() -> InMemoryVectorStore:
    if not DEPO.exists():
        raise SystemExit(
            f"Önce ingestion'ı çalıştır: uv run bolum10_doc_helper/01_ingestion.py ({DEPO.name} yok)"
        )
    return InMemoryVectorStore.load(str(DEPO), embedding=embeddings())
