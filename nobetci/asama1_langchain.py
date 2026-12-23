"""Aşama 1: LangChain. Soruyu modele sor, cevabı al.

Çalıştır:       uv run nobetci/asama1_langchain.py
Başka modelle:  MODEL=gemma3:270m uv run nobetci/asama1_langchain.py
"""

import sys
import time

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama

from ortak import MODEL, SORU, collect_runs, langsmith_linki

# 1) PROMPT: içinde {soru} boşluğu olan mesaj şablonu
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Nöbetçi developer'a yardım eden bir asistansın. Türkçe, en fazla 3 kısa maddeyle cevap ver.",
        ),
        ("human", "{soru}"),
    ]
)

# 2) MODEL: cevabı üreten LLM. Bu makinede, Ollama üzerinde çalışıyor
model = ChatOllama(
    model=MODEL,
    temperature=0,  # 0 = mümkün olduğunca hep aynı cevap
    # modelin "düşünme" metnini cevaptan ayırır (kullandıklarımızdan sadece qwen3'te var)
    reasoning=True if MODEL.startswith("qwen3") else None,
)

# 3) PARSER: modelin döndürdüğü mesaj nesnesinden sadece metni al
parser = StrOutputParser()

# Üç parçayı birbirine bağla: birinin çıktısı sonrakinin girdisi
chain = prompt | model | parser


if __name__ == "__main__":
    soru = sys.argv[1] if len(sys.argv) > 1 else SORU

    print("\n[prompt] Şablon dolduruldu, modele giden mesajlar:")
    for mesaj in prompt.invoke({"soru": soru}).to_messages():
        print(f"         {mesaj.type:<6} | {mesaj.content}")

    print(f"\n[model]  {MODEL} düşünüyor...")
    basla = time.time()
    with collect_runs() as kayit:
        cevap = chain.invoke({"soru": soru})

    print(f"[parser] Metin alındı ({time.time() - basla:.0f} sn)\n")
    print("CEVAP")
    print(cevap)
    print(f"\nLangSmith: {langsmith_linki(kayit)}")
