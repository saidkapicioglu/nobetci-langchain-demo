"""Bölüm 11 demolarının ortak ayarları. Kursta bu bölümün kodu yok (teori); demolar bizim."""

import os

from dotenv import load_dotenv

load_dotenv()
os.environ["LANGSMITH_PROJECT"] = "prompt-engineering"

from langchain_ollama import ChatOllama

MODEL = os.getenv("MODEL", "qwen3:4b")


def llm():
    return ChatOllama(
        model=MODEL, temperature=0, reasoning=MODEL.startswith("qwen3") or None
    )
