"""Bölüm 9 demolarının ortak ayarları: LLM, embedding modeli, vektör deposu dosyası.

Kurstan farkımız (hepsi yerel, hiçbir veri makineden çıkmıyor):
  OpenAIEmbeddings      -> OllamaEmbeddings (yerel embedding modeli)
  PineconeVectorStore   -> InMemoryVectorStore (bellekte; JSON dosyasına kaydediliyor)
  ChatOpenAI            -> ChatOllama (qwen3:4b)
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
os.environ["LANGSMITH_PROJECT"] = "rag"

from langchain_core.vectorstores import InMemoryVectorStore
from langchain_ollama import ChatOllama, OllamaEmbeddings

KLASOR = Path(__file__).parent
BLOG = KLASOR / "vektor_veritabani.txt"
DEPO = KLASOR / "vektor_deposu.json"  # kursta: Pinecone index'i

MODEL = os.getenv("MODEL", "qwen3:4b")
# embeddinggemma: Google'ın 300M parametrelik, çok dilli (Türkçe dahil) embedding modeli
EMBED_MODEL = os.getenv("EMBED_MODEL", "embeddinggemma")


def llm():
    return ChatOllama(
        model=MODEL, temperature=0, reasoning=MODEL.startswith("qwen3") or None
    )


def embeddings():
    return OllamaEmbeddings(model=EMBED_MODEL)


def depoyu_yukle() -> InMemoryVectorStore:
    if not DEPO.exists():
        raise SystemExit(
            f"Önce ingestion'ı çalıştır: uv run bolum9_rag/01_ingestion.py ({DEPO.name} yok)"
        )
    return InMemoryVectorStore.load(str(DEPO), embedding=embeddings())
