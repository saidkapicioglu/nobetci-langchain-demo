"""Demo 16.2 (Ders 113-122): Corrective RAG (CRAG).

Klasik RAG: getir -> üret. Getirilen parça alakasızsa model ya uydurur ya "bilmiyorum" der.
CRAG araya bir hakem koyuyor: her parçayı "soruyla ilgili mi?" diye notla, ilgisizi at;
ilgisiz parça çıktıysa eksik kalan bilgiyi web'den (Tavily) tamamla, sonra üret.

    START -> retrieve -> grade_documents --(hepsi ilgili)--> generate -> END
                                        \--(ilgisiz var)--> websearch -> generate

Depo: Bölüm 10'daki LangChain dokümanı (1297 parça). Yeni ingestion yok.

İki soru soruluyor ki iki kol da görünsün:
1. Depoda cevabı olan soru -> parçalar ilgili -> doğrudan üret.
2. Depoda cevabı olmayan soru -> parçalar ilgisiz -> atılıyor, web'de aranıyor.

Çalıştır (~3-5 dk):  uv run bolum16_agentic_rag/02_corrective_rag.py
Kendi sorun:        uv run bolum16_agentic_rag/02_corrective_rag.py "LangGraph'ta interrupt nedir?"
"""

import sys

from ortak import calistir, graf_kur

SORULAR = (
    [sys.argv[1]]
    if len(sys.argv) > 1
    else [
        "LangGraph'ta checkpointer ne işe yarar?",  # depoda var
        "LangChain şirketi en son kaç dolar yatırım aldı?",  # depoda yok -> web
    ]
)

app = graf_kur("crag")
for soru in SORULAR:
    print("=" * 80)
    son = calistir(app, soru)
    print(f"Web araması yapıldı mı: {'evet' if son.get('web_search') else 'hayır'}")
