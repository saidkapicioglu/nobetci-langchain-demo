"""Demo 16.1 (Ders 119, 124, 125): Hakemleri (grader) tek tek test etmek.

Kursta graph/chains/tests/test_chains.py (pytest). Biz pytest'siz, tablo halinde yazdırıyoruz.
Hakem = Pydantic şemalı küçük bir sınıflandırıcı. Çıktısı metin değil, nesne
(yes/no, True/False, "vectorstore"/"websearch"); graf bu değere göre yön seçiyor.

Ana fikir: LLM'li parçalar da unit test edilebilir. Beklenen / gelen karşılaştırması.

Çalıştır (~10 LLM çağrısı, ~3-4 dk):  uv run bolum16_agentic_rag/01_hakemler.py
"""

import time

from ortak import (
    MODEL,
    answer_grader,
    depoyu_yukle,
    generation_chain,
    hallucination_grader,
    kaynak,
    question_router,
    retrieval_grader,
)

SORU = "LangGraph'ta checkpointer ne işe yarar?"
ALAKASIZ = "Pizza hamuru nasıl yapılır?"
PIZZA_CEVAP = "Pizza hamuru için un, su, maya ve tuzu karıştırıp bir saat mayalandırın."

doc = depoyu_yukle().similarity_search(SORU, k=1)[0]
print(f"Model: {MODEL}\nTest parçası: {kaynak(doc)}\n")

basla = time.perf_counter()
cevap = generation_chain.invoke({"context": doc.page_content, "question": SORU})
print(
    f"Üretilen cevap ({time.perf_counter() - basla:.0f} sn): {' '.join(cevap.split())[:160]}...\n"
)

TESTLER = [
    (
        "doküman hakemi",
        retrieval_grader,
        {"question": SORU, "document": doc.page_content},
        "yes",
    ),
    (
        "doküman hakemi",
        retrieval_grader,
        {"question": ALAKASIZ, "document": doc.page_content},
        "no",
    ),
    (
        "halüsinasyon hakemi",
        hallucination_grader,
        {"documents": doc.page_content, "generation": cevap},
        True,
    ),
    (
        "halüsinasyon hakemi",
        hallucination_grader,
        {"documents": doc.page_content, "generation": PIZZA_CEVAP},
        False,
    ),
    ("cevap hakemi", answer_grader, {"question": SORU, "generation": cevap}, True),
    (
        "cevap hakemi",
        answer_grader,
        {"question": SORU, "generation": PIZZA_CEVAP},
        False,
    ),
    ("router", question_router, {"question": SORU}, "vectorstore"),
    ("router", question_router, {"question": ALAKASIZ}, "websearch"),
    ("router", question_router, {"question": "Bugün dolar kuru kaç TL?"}, "websearch"),
]

print(f"{'Hakem':<20} {'Girdi':<44} {'Beklenen':<12} {'Gelen':<12} {'':2} Süre")
print("-" * 100)
dogru = 0
for ad, hakem, girdi, beklenen in TESTLER:
    basla = time.perf_counter()
    sonuc = hakem.invoke(girdi)
    gelen = getattr(sonuc, "binary_score", None)
    if gelen is None:
        gelen = sonuc.datasource
    tamam = gelen == beklenen
    dogru += tamam
    ozet = girdi.get("generation", girdi.get("question", ""))
    ozet = ("cevap: " if "generation" in girdi else "soru: ") + " ".join(ozet.split())
    print(
        f"{ad:<20} {ozet[:42]:<44} {str(beklenen):<12} {str(gelen):<12} "
        f"{'✓' if tamam else '✗':2} {time.perf_counter() - basla:.0f} sn"
    )

print(f"\n{dogru}/{len(TESTLER)} test geçti")
