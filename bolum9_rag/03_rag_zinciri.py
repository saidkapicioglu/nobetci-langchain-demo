"""Demo 10 (Bölüm 9, Ders 49–50): RAG'in 2. fazı, RETRIEVAL + GENERATION.

Aynı soru 3 şekilde:
  0. RAG'siz       : soru doğrudan LLM'e (model bilmiyorsa uydurur)
  1. LCEL'siz RAG  : retriever -> metni birleştir -> prompt -> LLM (adım adım, elle)
  2. LCEL ile RAG  : aynı akış tek bir chain olarak (LangSmith'te tek trace)

Çalıştır:  uv run bolum9_rag/03_rag_zinciri.py          (üçü birden)
Tek tanesi: uv run bolum9_rag/03_rag_zinciri.py 2
Başka soru: SORU="..." uv run bolum9_rag/03_rag_zinciri.py 0 2
"""

import os
import sys
import time
from operator import itemgetter

from langchain_core.messages import HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from ortak import MODEL, depoyu_yukle, llm

# Soruyu değiştir: SORU="..." uv run bolum9_rag/03_rag_zinciri.py 0 2
SORU = os.getenv("SORU", "what is Pinecone in machine learning?")

model = llm()
retriever = depoyu_yukle().as_retriever(search_kwargs={"k": 3})  # en yakın 3 chunk

prompt_template = ChatPromptTemplate.from_template(
    """Answer the question based only on the following context:

{context}

Question: {question}

Provide a detailed answer:"""
)


def format_docs(docs):
    """Bulunan chunk'ları tek bir metne birleştir."""
    return "\n\n".join(doc.page_content for doc in docs)


# 0. RAG'SİZ
def rag_siz(soru):
    return model.invoke([HumanMessage(content=soru)]).content


# 1. LCEL'SİZ RAG: her adım elle
def rag_lcel_siz(soru):
    docs = retriever.invoke(soru)  # 1. ilgili chunk'ları bul
    context = format_docs(docs)  # 2. tek metne birleştir
    messages = prompt_template.format_messages(
        context=context, question=soru
    )  # 3. prompt
    return model.invoke(messages).content  # 4. cevap


# 2. LCEL İLE RAG: aynı akış, tek chain
# RunnablePassthrough.assign: girdideki "question"u koru, yanına "context" ekle
rag_chain = (
    RunnablePassthrough.assign(context=itemgetter("question") | retriever | format_docs)
    | prompt_template
    | model
    | StrOutputParser()  # AIMessage yerine düz metin
)

YONTEMLER = {
    "0": ("RAG'siz (doğrudan LLM)", lambda: rag_siz(SORU)),
    "1": ("LCEL'siz RAG (adım adım)", lambda: rag_lcel_siz(SORU)),
    "2": ("LCEL ile RAG (chain)", lambda: rag_chain.invoke({"question": SORU})),
}

if __name__ == "__main__":
    secim = sys.argv[1:] or list(YONTEMLER)
    print(f"Soru: {SORU}  (model: {MODEL})")
    for anahtar in secim:
        baslik, calistir = YONTEMLER[anahtar]
        basla = time.perf_counter()
        cevap = calistir()
        print("\n" + "=" * 70)
        print(f"{anahtar}. {baslik}  ({time.perf_counter() - basla:.1f} sn)")
        print("=" * 70)
        print(cevap.strip())
