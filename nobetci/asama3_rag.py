"""Aşama 3: RAG. Nöbetçi çözümü artık ekibin runbook'larından söylüyor.

Çalıştır:  uv run nobetci/asama3_rag.py
"""

import sys

from langchain.agents import create_agent
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import chain

from araclar import log_ara, son_deploylar
from ortak import SORU, agenti_izle, calistir, llm
from runbook import parcalar, runbook_ara

DEDEKTIF_TALIMATI = """Şu an 22 Aralık 2026, saat 14:08. Araçlarla logları ve son deploy'ları kontrol et.
Türkçe 2 kısa cümle yaz: 1) logdaki hata ne, saat kaçta başladı, 2) hangi sürümden hangi sürüme geçilmiş.
Yalnızca tespit yaz."""

# 2. aşamadaki agent. Tek fark: artık çözüm önermiyor, sadece sorunu buluyor
dedektif = create_agent(
    model=llm(),
    tools=[log_ara, son_deploylar],
    system_prompt=DEDEKTIF_TALIMATI,
)

# 1. aşamadaki zincir. Prompt'ta artık iki boşluk var: bulgu ve runbook
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            # Olumlu cümleler bilinçli: küçük model "ekleme", "artırma" gibi sözleri ters anlayabiliyor
            """Nöbetçi developer'a ne yapacağını söyleyen bir asistansın.
Cevabın yalnızca aşağıdaki runbook'un adımlarından oluşsun, yasakları da belirt.
Türkçe, en fazla 4 kısa madde yaz. Son satır: "Kaynak: dosya adı".""",
        ),
        ("human", "Sorun: {bulgu}\n\nRunbook:\n{runbook}"),
    ]
)
cevapla = prompt | llm() | StrOutputParser()


@chain  # LangSmith'te bütün adımlar tek kayıt altında görünsün
def nobetci(soru: str) -> str:
    # Sorunu bul (2. aşama)
    bulgu = agenti_izle(dedektif, soru)
    print(f"[bulgu]  {bulgu}")

    # R: ilgili runbook parçalarını getir. Bunu model değil, kodumuz her seferinde yapıyor
    bulunan = runbook_ara(bulgu)
    print("[arama]  Runbook'larda en yakın 3 parça:")
    for parca in bulunan:
        print(
            f"         | {parca.metadata['kaynak']} > {parca.page_content.splitlines()[1]}"
        )

    # A: parçaları prompt'a ekle,  G: cevabı ürettir
    print("[model]  Runbook'u okuyup cevabı yazıyor...")
    metin = "\n\n".join(f"[{p.metadata['kaynak']}]\n{p.page_content}" for p in bulunan)
    return cevapla.invoke({"bulgu": bulgu, "runbook": metin})


if __name__ == "__main__":
    print(f"\n[hazırlık] Runbook'lar {len(parcalar)} parçaya bölündü, vektöre çevrildi")
    calistir(nobetci.invoke, sys.argv[1] if len(sys.argv) > 1 else SORU)
