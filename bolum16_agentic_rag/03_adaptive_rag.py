"""Demo 16.3 (Ders 123-125): Adaptive RAG = Router + Corrective RAG + Self-RAG.

Bölümün son grafı. CRAG'a iki karar noktası ekleniyor:
1. Router (başta): Soru deponun konusu mu? Değilse depoya hiç gitme, doğrudan web'de ara.
2. Self-RAG (sonda): Cevap dokümanlara dayanıyor mu (halüsinasyon hakemi), soruyu
   karşılıyor mu (cevap hakemi)? Dayanmıyorsa tekrar üret, karşılamıyorsa web'de ara.

Kurstan farkımız: Self-RAG döngüsüne deneme sınırı koyduk (MAX_DENEME=2). Kursun kodunda
sınır yok ve LangGraph'ın varsayılan recursion_limit'i 10.007, yani pratikte sonsuz döngü.

Önce grafın mermaid çizimi basılıyor (mermaid.live'a yapıştır = slayt görseli), sonra iki soru:
biri depoya, biri doğrudan web'e gidiyor.

Çalıştır (~4-6 dk):  uv run bolum16_agentic_rag/03_adaptive_rag.py
Tek soru:           uv run bolum16_agentic_rag/03_adaptive_rag.py "LangChain'de agent'a araç nasıl eklenir?"
"""

import sys

from ortak import calistir, graf_kur

SORULAR = (
    [sys.argv[1]]
    if len(sys.argv) > 1
    else [
        "LangChain'de bir agent'a araç (tool) nasıl eklenir?",  # depo konusu -> RAG
        "2024 Nobel Fizik Ödülü'nü kim kazandı?",  # depo dışı -> doğrudan web
    ]
)

app = graf_kur("adaptive")
print("Grafın şekli (mermaid):\n")
print(app.get_graph().draw_mermaid())

for soru in SORULAR:
    print("=" * 80)
    calistir(app, soru)
