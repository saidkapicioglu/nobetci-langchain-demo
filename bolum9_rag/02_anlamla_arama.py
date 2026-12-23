"""Demo 9 (Bölüm 9, Ders 43 + 52): Anlamla arama (semantic search). LLM YOK.

Soru da aynı embedding modelinden geçip vektöre dönüşüyor; vektör deposu ona
en yakın chunk'ları buluyor. Skor = cosine benzerliği (1'e yakın = anlamca çok yakın).

Karşılaştırma: Blogla ilgili bir soru ile alakasız bir sorunun skorları.
Ayrıca soruda geçen kelimeler metinde birebir geçmese de doğru parça bulunuyor.

Çalıştır:  uv run bolum9_rag/02_anlamla_arama.py
Kendi sorun: uv run bolum9_rag/02_anlamla_arama.py "vektör veritabanı neden hızlı?"
"""

import sys
import time

from ortak import depoyu_yukle

vectorstore = depoyu_yukle()


def ara(soru: str, k: int = 3):
    basla = time.perf_counter()
    sonuclar = vectorstore.similarity_search_with_score(soru, k=k)
    print(f'\nSoru: "{soru}"  ({time.perf_counter() - basla:.2f} sn)')
    for doc, skor in sonuclar:
        ozet = " ".join(doc.page_content.split())[:110]
        print(f"  skor {skor:.3f} | {ozet}...")
    return sonuclar


if len(sys.argv) > 1:
    ara(sys.argv[1])
else:
    ilgili = ara("What is a vector database used for?")
    alakasiz = ara("What is the best pizza in Naples?")
    turkce = ara("Vektör veritabanları hangi şirketler tarafından geliştiriliyor?")
    print(
        f"\nEn iyi skor -> ilgili: {ilgili[0][1]:.3f} | alakasız: {alakasiz[0][1]:.3f} "
        f"| Türkçe soru, İngilizce metin: {turkce[0][1]:.3f}"
    )
    print("Alakasız soruda da 'en yakın' parçalar geliyor ama skor belirgin düşük.")
    print("Bu yüzden production'da genelde bir skor eşiği konur.")
