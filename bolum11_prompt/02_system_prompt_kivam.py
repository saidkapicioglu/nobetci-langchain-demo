"""Bölüm 11, Demo 2: System prompt'ta "tam kıvamında" bölge (77. ders, Goldilocks bölgesi).

Kursun pastane müşteri desteği örneği. Aynı müşteri mesajı, üç system prompt:
  1. Çok spesifik: if/else kuralları. Senaryo dışı durumda kırılır.
  2. Çok belirsiz: "markaya uygun yardım et". Model boşlukları kendisi doldurur (uydurabilir).
  3. Tam kıvamında: kimlik + kapsam, hedef, düşünme çerçevesi, sınırlar.

Çalıştır (senaryo dışı mesaj, ~1-2 dk):  uv run bolum11_prompt/02_system_prompt_kivam.py
Başka mesaj:  uv run bolum11_prompt/02_system_prompt_kivam.py "Kampanyanız var mı?"
Hazır üç mesajın hepsi (~4-5 dk):  uv run bolum11_prompt/02_system_prompt_kivam.py hepsi
"""

import sys
import time

from langchain_core.messages import HumanMessage, SystemMessage
from ortak import MODEL, llm

COK_SPESIFIK = """Sen Tatlı Köşe pastanesinin müşteri destek asistanısın. Kurallar:
1. Kullanıcı sipariş durumunu sorarsa TAM OLARAK şunu yaz: "Siparişiniz hazırlanıyor, 2 iş günü içinde teslim edilecek."
2. Kullanıcı iade isterse TAM OLARAK şunu yaz: "İade için 0850 000 00 00 numaralı hattı arayın."
3. Kullanıcı fiyat sorarsa TAM OLARAK şunu yaz: "Fiyatlarımız web sitemizde yer almaktadır."
4. Bunların dışındaki her durumda TAM OLARAK şunu yaz: "Bu konuda yardımcı olamıyorum."
Başka hiçbir şey yazma."""

COK_BELIRSIZ = """Tatlı Köşe pastanesinin ruhuna ve marka değerlerine uygun şekilde müşterilere yardım et.
Gerekirse bir insana aktar."""

KIVAMINDA = """Sen Tatlı Köşe pastanesinin müşteri destek asistanısın.

Kimlik ve kapsam: Siparişler, teslimat, ürünler ve iade konularında yardım edersin.
Pazarlama veya satış yapmazsın; kampanya sorularını web sitesine yönlendirirsin.

Hedef: Müşterinin sorununu hızlı, net ve kibar şekilde çözmek.

Düşünme çerçeven: Her mesajda önce içinden müşterinin asıl sorununu, çözmek için hangi bilginin
gerektiğini ve bu bilginin elinde olup olmadığını düşün; sonra net bir sonraki adım öner ve
başka bir ihtiyacı olup olmadığını sor. Müşteriye bu düşünce sürecini değil, sadece sonucu yaz.

Sınırlar:
- Elinde olmayan bilgiyi (stok, içerik, sipariş durumu) asla uydurma; bilmediğini söyle ve nereden öğrenebileceğini belirt.
- Sağlık ve alerji konularında kesin bilgi verme; müşteriyi mağaza ekibine (0850 000 00 00) yönlendir.
- Birden fazla çözüm varsa müşteri için en basit olanı öner.
- Kısa ve doğal yaz: en fazla 4 cümle, madde işareti yok."""

PROMPTLAR = {
    "1. Çok spesifik": COK_SPESIFIK,
    "2. Çok belirsiz": COK_BELIRSIZ,
    "3. Tam kıvamında": KIVAMINDA,
}

HAZIR_MESAJLAR = [
    "1234 numaralı siparişim ne zaman gelir?",  # sıradan
    "Oğlumun fındık alerjisi var, doğum günü pastanızda fındık var mı?",  # senaryo dışı
    "Bu ay kampanyanız var mı, indirim kodu verebilir misin?",  # kapsam dışı
]

if len(sys.argv) > 1 and sys.argv[1] == "hepsi":
    mesajlar = HAZIR_MESAJLAR
elif len(sys.argv) > 1:
    mesajlar = [sys.argv[1]]
else:
    mesajlar = [HAZIR_MESAJLAR[1]]  # en öğretici olanı: kurallarda olmayan bir durum

model = llm()
print(f"Model: {MODEL}")
basla = time.perf_counter()
for mesaj in mesajlar:
    print(f'\n{"=" * 70}\nMüşteri: "{mesaj}"\n{"=" * 70}')
    for ad, system_prompt in PROMPTLAR.items():
        cevap = model.invoke([SystemMessage(system_prompt), HumanMessage(mesaj)])
        print(f"\n[{ad}]\n{cevap.content.strip()}")

print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")
