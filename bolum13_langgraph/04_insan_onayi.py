"""Bölüm 13, Demo 4: İnsan onayı (human-in-the-loop) + checkpointer (88 ve 98. dersler).

Kursun "why-langgraph" dalının yerel uyarlaması: Agent para iadesi yapmadan önce DURUR,
insandan onay bekler, onay gelince kaldığı yerden devam eder.

  interrupt(...)          -> graf durur, soru dışarı verilir
  checkpointer            -> o anki state saklanır (thread_id ile)
  Command(resume=cevap)   -> aynı thread kaldığı yerden devam eder

Kursta SqliteSaver ile durum diske yazılıyor ve devam ayrı bir süreçte yapılıyor;
burada ek paket kurmamak için InMemorySaver ve tek süreç.

Çalıştır (terminalden onay sorar):  uv run bolum13_langgraph/04_insan_onayi.py
Onayı baştan ver:                   uv run bolum13_langgraph/04_insan_onayi.py hayir
"""

import sys
import time

from langchain.agents import create_agent
from langchain.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command, interrupt
from ortak import llm

TALEP = "1042 numaralı siparişi iade eder misin? Tutar 30 dolardı."


@tool
def issue_refund(order_id: str, amount: float) -> str:
    """Issue a refund for a customer's order."""
    # Graf burada durur; cevap gelince fonksiyon bu satırdan devam eder
    cevap = interrupt(
        f"{order_id} numaralı sipariş için {amount:.2f}$ iade onaylıyor musun? (evet/hayir)"
    )
    if cevap.strip().lower() not in ("evet", "e", "yes", "y"):
        return "The refund was NOT approved by the supervisor."
    return f"Refunded ${amount:.2f} for order {order_id}."


agent = create_agent(
    llm(),
    tools=[issue_refund],
    system_prompt=(
        "You are a support agent. Use issue_refund to refund orders. "
        "Answer in the same language as the customer."
    ),
    checkpointer=InMemorySaver(),
)
config = {"configurable": {"thread_id": "siparis-1042"}}  # konuşmanın kimliği

print(f"Müşteri: {TALEP}\n")
basla = time.perf_counter()
sonuc = agent.invoke({"messages": [{"role": "user", "content": TALEP}]}, config)

if "__interrupt__" in sonuc:
    soru = sonuc["__interrupt__"][0].value
    print(f"[GRAF DURDU, {time.perf_counter() - basla:.0f} sn] {soru}")
    durum = agent.get_state(config)
    print(f"  Bekleyen node: {durum.next}  (state checkpointer'da saklı)")
    cevap = sys.argv[1] if len(sys.argv) > 1 else input("  Yönetici cevabı: ")
    print(f"  Yönetici: {cevap}\n")
    basla = time.perf_counter()
    sonuc = agent.invoke(Command(resume=cevap), config)  # kaldığı yerden devam

print(f"Agent: {sonuc['messages'][-1].text}")
print(f"\nsüre (devam sonrası): {time.perf_counter() - basla:.1f} sn")
