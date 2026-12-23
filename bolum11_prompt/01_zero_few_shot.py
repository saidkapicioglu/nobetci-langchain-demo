"""Bölüm 11, Demo 1: Zero-shot vs few-shot (71–72. dersler).

Aynı görev, iki prompt:
  Zero-shot: Örnek yok, sadece soru. Model formatı kendi seçer (uzun, her seferinde farklı).
  Few-shot:  4 örnek "mesaj -> ETİKET". Talimat bile yok; model kalıbı örneklerden çıkarır.

Mesaj: Uzun bir şartname yazmak yerine 3-4 örnek ver.

Çalıştır:  uv run bolum11_prompt/01_zero_few_shot.py
"""

import time

from langchain_core.prompts import (
    ChatPromptTemplate,
    FewShotChatMessagePromptTemplate,
)
from ortak import MODEL, llm

MUSTERI_MESAJLARI = [
    "Siparişim 5 gündür yolda, hâlâ gelmedi.",
    "Kartımdan aynı sipariş için iki kez ücret çekilmiş.",
    "Aldığım ayakkabı küçük geldi, geri göndermek istiyorum.",
]

# ZERO-SHOT: hiç örnek yok
zero_shot = ChatPromptTemplate.from_messages(
    [("human", "Bu müşteri mesajı hangi kategoriye girer?\n\n{mesaj}")]
)

# FEW-SHOT: örnekler (test mesajlarından farklı). LangChain'in hazır şablonu:
ORNEKLER = [
    {"mesaj": "Kargom yanlış adrese gitmiş.", "etiket": "KARGO"},
    {"mesaj": "Ödeme yaptım ama siparişim onaylanmadı.", "etiket": "ODEME"},
    {"mesaj": "Ürün kırık geldi, paramı geri istiyorum.", "etiket": "IADE"},
    {"mesaj": "Mağazanız kaçta açılıyor?", "etiket": "DIGER"},
]
ornek_sablonu = ChatPromptTemplate.from_messages(
    [("human", "{mesaj}"), ("ai", "{etiket}")]
)
few_shot = ChatPromptTemplate.from_messages(
    [
        FewShotChatMessagePromptTemplate(
            examples=ORNEKLER, example_prompt=ornek_sablonu
        ),
        ("human", "{mesaj}"),
    ]
)

model = llm()
zero_chain = zero_shot | model
few_chain = few_shot | model

print(f"Model: {MODEL}\n")
basla = time.perf_counter()
# batch: aynı chain'i birden fazla girdiyle çağırır (Ollama sırayla işler)
girdiler = [{"mesaj": m} for m in MUSTERI_MESAJLARI]
zero_cevaplar = zero_chain.batch(girdiler)
few_cevaplar = few_chain.batch(girdiler)

for mesaj, z, f in zip(MUSTERI_MESAJLARI, zero_cevaplar, few_cevaplar):
    z_metin = z.content.strip().replace("\n", " ")
    print(f'Müşteri: "{mesaj}"')
    print(f"  Zero-shot ({len(z.content)} karakter): {z_metin[:160]}...")
    print(f"  Few-shot  ({len(f.content)} karakter): {f.content.strip()}")
    print()

print(f"süre: {time.perf_counter() - basla:.1f} sn")
