"""Aşama 2: Agent. Modele iki araç ver, hangisini ne zaman kullanacağına kendisi karar versin.

Çalıştır:  uv run nobetci/asama2_agent.py
"""

import sys

from langchain.agents import create_agent

from araclar import log_ara, son_deploylar
from ortak import SORU, agenti_izle, calistir, llm

TALIMAT = """Nöbetçi developer'a yardım eden bir asistansın. Şu an 22 Aralık 2026, saat 14:08.
Cevap vermeden önce araçlarla logları ve son deploy'ları kontrol et.
Sadece araçlardan gördüğün bilgiye dayan. Türkçe, en fazla 3 kısa maddeyle cevap ver."""

# 1. aşamadan farkı: artık sabit bir zincir yok. Model + araçlar + talimat veriyoruz,
# "araç iste, sonucu oku, tekrar düşün" döngüsünü create_agent kuruyor.
agent = create_agent(
    model=llm(),
    tools=[log_ara, son_deploylar],
    system_prompt=TALIMAT,
)


def nobetci(soru: str) -> str:
    return agenti_izle(agent, soru)


if __name__ == "__main__":
    calistir(nobetci, sys.argv[1] if len(sys.argv) > 1 else SORU)
