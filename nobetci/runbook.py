"""RAG'in arama kısmı: runbook'ları anlamına göre aranabilir hale getir.

Aramayı tek başına dene (LLM yok, saniyeler sürer):
    uv run nobetci/runbook.py "müşteriler ödeme yapamıyor"
"""

import sys
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_ollama import OllamaEmbeddings

RUNBOOKLAR = Path(__file__).parent / "veri" / "runbooklar"


def parcala(dosya: Path) -> list[Document]:
    """Bir dokümanı başlıklarından böler. Her parça doküman adını da taşır."""
    baslik, *bolumler = dosya.read_text(encoding="utf-8").split("\n## ")
    return [
        Document(
            page_content=f"{baslik.strip()}\n{b.strip()}",
            metadata={"kaynak": dosya.name},
        )
        for b in bolumler
    ]


# 1. FAZ: HAZIRLIK. Dokümanları parçala, her parçayı sayı dizisine (vektöre) çevir, sakla
parcalar = [p for dosya in sorted(RUNBOOKLAR.glob("*.md")) for p in parcala(dosya)]
depo = InMemoryVectorStore(OllamaEmbeddings(model="embeddinggemma"))
depo.add_documents(parcalar)


# 2. FAZ: ARAMA. Sorunu da vektöre çevir, anlamca en yakın 3 parçayı getir
getirici = depo.as_retriever(search_kwargs={"k": 3})


def runbook_ara(sorun: str) -> list[Document]:
    return getirici.invoke(sorun)


if __name__ == "__main__":
    soru = sys.argv[1] if len(sys.argv) > 1 else "bağlantı havuzu dolu"
    print(f"\n{len(parcalar)} parça var. Aranan: {soru}\n")
    print("yakınlık  kaynak")
    for parca, yakinlik in depo.similarity_search_with_score(soru, k=len(parcalar)):
        bolum = parca.page_content.splitlines()[1]
        print(f"  {yakinlik:.2f}    {parca.metadata['kaynak']} > {bolum}")
