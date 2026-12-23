"""Demo 8 (Bölüm 9, Ders 43–47): RAG'in 1. fazı, INGESTION (veriyi içeri almak).

  1. Yükle   : blog yazısı -> Document (page_content + metadata)
  2. Böl     : CharacterTextSplitter(chunk_size=1000, chunk_overlap=0) -> chunk'lar
  3. Vektöre çevir: her chunk embedding modelinden geçer -> sayı dizisi
  4. Sakla   : vektör + metin + metadata vektör deposuna (bizde JSON dosyası)

Bu iş bir kere yapılır (veri değişince tekrar). Sorular 02 ve 03'te.
Çalıştır:  uv run bolum9_rag/01_ingestion.py
"""

import time

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import CharacterTextSplitter
from ortak import BLOG, DEPO, EMBED_MODEL, embeddings

basla = time.perf_counter()

# 1. YÜKLE: Kursta UnstructuredLoader. Loader'ın işi kaynağı Document'a çevirmek;
#    düz bir txt için bunu kendimiz yapıyoruz (ek paket yok, sonuç aynı)
document = Document(
    page_content=BLOG.read_text(encoding="utf-8"), metadata={"source": BLOG.name}
)
print(f"1. Yüklendi: {BLOG.name} ({len(document.page_content)} karakter)")

# 2. BÖL
text_splitter = CharacterTextSplitter(chunk_size=1000, chunk_overlap=0)
texts = text_splitter.split_documents([document])
print(
    f"2. Bölündü: {len(texts)} chunk (ör. 1. chunk {len(texts[0].page_content)} karakter)"
)

# 3. VEKTÖRE ÇEVİR (merak için bir tanesine bakalım)
emb = embeddings()
ornek = emb.embed_query(texts[0].page_content)
print(f"3. Embedding modeli: {EMBED_MODEL}")
print(
    f"   1. chunk'ın vektörü: {len(ornek)} sayı -> {[round(x, 3) for x in ornek[:6]]} ..."
)

# 3+4. Hepsini vektöre çevir ve depola (kursta PineconeVectorStore.from_documents)
vectorstore = InMemoryVectorStore.from_documents(texts, emb)
vectorstore.dump(str(DEPO))
print(f"4. Depolandı: {len(texts)} vektör -> {DEPO.name}")
print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")
