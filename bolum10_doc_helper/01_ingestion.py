"""Demo 11 (Bölüm 10, Ders 55–62): LangChain dokümantasyonunu vektör deposuna almak.

  1. Bul    : docs.langchain.com/llms.txt -> Python dokümanının bütün .md sayfaları
  2. Çek    : TavilyExtract, 20'şerli gruplar, gruplar AYNI ANDA (asyncio.gather)
  3. Böl    : RecursiveCharacterTextSplitter(chunk_size=4000, chunk_overlap=200)
  4. Vektör : yerel embedding modeli, gruplar halinde
  5. Sakla  : dokuman_deposu.json

Çalıştır:  uv run bolum10_doc_helper/01_ingestion.py
Az sayfayla dene: SAYFA=20 uv run bolum10_doc_helper/01_ingestion.py
Not: Sayfaları Tavily çekiyor (internet; ~5 sayfa = 1 Tavily kredisi). Embedding yerel.
"""

import asyncio
import os
import re
import time

import requests
from ayarlar import DEPO, EMBED_MODEL, embeddings
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_tavily import TavilyExtract
from langchain_text_splitters import RecursiveCharacterTextSplitter

LLMS_TXT = "https://docs.langchain.com/llms.txt"
tavily_extract = TavilyExtract()


def get_documentation_urls() -> list[str]:
    """llms.txt: sitenin LLM'ler için yazılmış haritası. Her sayfanın temiz .md hali var."""
    llms_txt = requests.get(LLMS_TXT, timeout=30).text
    python_line = next(
        line for line in llms_txt.splitlines() if "Build / Python" in line
    )
    python_index = re.search(r"\((https://\S+?\.txt)\)", python_line).group(1)
    index = requests.get(python_index, timeout=30).text
    urls = re.findall(r"\((https://docs\.langchain\.com/\S+?\.md)\)", index)
    return [url for url in urls if "/oss/python/" in url]


async def extract_batch(urls: list[str], batch_num: int) -> list[dict]:
    response = await tavily_extract.ainvoke(input={"urls": urls})
    results = response.get("results", [])
    print(f"   grup {batch_num}: {len(results)}/{len(urls)} sayfa çekildi")
    return results


async def async_extract(url_batches: list[list[str]]) -> list[Document]:
    # Bütün gruplar aynı anda (.NET'te Task.WhenAll)
    tasks = [extract_batch(batch, i + 1) for i, batch in enumerate(url_batches)]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_docs = []
    for batch_num, batch_results in enumerate(results, start=1):
        if isinstance(batch_results, Exception):  # bir grup patlarsa logla, devam et
            print(f"   grup {batch_num} HATA: {batch_results}")
            continue
        for result in batch_results:
            if not result.get("raw_content"):
                continue
            # metadata'daki kaynak URL, cevapta kaynak göstermek için şart
            all_docs.append(
                Document(
                    page_content=result["raw_content"],
                    metadata={"source": result["url"]},
                )
            )
    return all_docs


async def main():
    basla = time.perf_counter()

    urls = get_documentation_urls()
    if limit := os.getenv("SAYFA"):
        urls = urls[: int(limit)]
    print(f"1. llms.txt: {len(urls)} doküman sayfası bulundu")

    url_batches = [urls[i : i + 20] for i in range(0, len(urls), 20)]
    print(f"2. TavilyExtract: {len(url_batches)} grup, aynı anda çekiliyor...")
    all_docs = await async_extract(url_batches)
    print(f"   {len(all_docs)} doküman ({time.perf_counter() - basla:.1f} sn)")

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=4000, chunk_overlap=200)
    chunks = text_splitter.split_documents(all_docs)
    print(f"3. Bölündü: {len(all_docs)} doküman -> {len(chunks)} chunk")

    # Kursta 500'lük gruplar paralel gidiyor (OpenAI/Pinecone rate limit'leri yüzünden).
    # Yerelde tek model var; grupları sırayla gönderip ilerlemeyi yazdırıyoruz.
    print(f"4. Embedding ({EMBED_MODEL}, yerel)...")
    t = time.perf_counter()
    vectorstore = InMemoryVectorStore(embeddings())
    for i in range(0, len(chunks), 100):
        vectorstore.add_documents(chunks[i : i + 100])
        print(f"   {min(i + 100, len(chunks))}/{len(chunks)} chunk")
    print(f"   embedding süresi: {time.perf_counter() - t:.1f} sn")

    vectorstore.dump(str(DEPO))
    print(f"5. Depolandı -> {DEPO.name}")
    print(f"\nToplam: {len(urls)} URL, {len(all_docs)} doküman, {len(chunks)} chunk")
    print(f"süre: {time.perf_counter() - basla:.1f} sn")


if __name__ == "__main__":
    asyncio.run(main())
