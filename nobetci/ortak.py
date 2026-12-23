"""Nöbetçi demosunun ortak parçaları: ayarlar, soru ve LangSmith bağlantısı.

.NET karşılığı: appsettings + küçük bir yardımcı sınıf.
"""

import asyncio
import os
import time

from dotenv import load_dotenv

load_dotenv()  # .env dosyasındaki anahtarları ortam değişkenlerine yükler
os.environ["LANGSMITH_PROJECT"] = "nobetci"  # bütün aşamalar LangSmith'te aynı projede

from langchain_core.tracers.context import collect_runs
from langchain_core.tracers.langchain import wait_for_all_tracers
from langchain_ollama import ChatOllama
from langsmith import Client

# Yedi aşamanın hepsinde aynı soru sorulur; değişen tek şey cevabın kalitesi.
SORU = "Ödeme servisi (odeme-api) 5 dakikadır 500 hatası dönüyor. Ne yapayım?"

MODEL = os.getenv("MODEL", "qwen3:4b")


def llm(dusun: bool = True) -> ChatOllama:
    """1. aşamadaki model, tek farkla: num_ctx. Araç sonuçları da sığsın diye hafızası büyük.

    dusun=False: model önce uzun uzun düşünmez, doğrudan cevaplar. Kısa kararlar için.
    """
    return ChatOllama(
        model=MODEL,
        temperature=0,
        reasoning=dusun if MODEL.startswith("qwen3") else None,
        num_ctx=16384,
    )


async def _link_al(calistirma) -> str:
    istemci = Client()
    proje = istemci.read_project(project_name="nobetci")
    sonuc = await istemci.runs.get_url(
        str(calistirma.id), project_id=str(proje.id), trace_id=str(calistirma.trace_id)
    )
    return sonuc.url


def langsmith_linki(kayit) -> str:
    """Az önceki çalıştırmanın LangSmith sayfası. Ulaşılamazsa demo bozulmaz."""
    if os.getenv("LANGSMITH_TRACING", "").lower() != "true":
        return "(kapalı, .env dosyasından açılır)"
    try:
        wait_for_all_tracers()
        return asyncio.run(_link_al(kayit.traced_runs[0]))
    except Exception as hata:
        return f"(alınamadı: {type(hata).__name__})"


def adimi_yazdir(mesaj) -> None:
    """Agent'ın her adımını terminalde göster."""
    if mesaj.type == "tool":
        print(f"[araç]   {mesaj.name} çalıştı, sonuç modele gönderildi:")
        for satir in mesaj.text.splitlines():
            print(f"         | {satir}")
    elif mesaj.tool_calls:
        for istek in mesaj.tool_calls:
            print(f"[model]  Araç istiyor: {istek['name']}({istek['args']})")
    else:
        print("[model]  Başka araç istemedi, cevabı yazdı")


def agenti_izle(agent, soru: str) -> str:
    """Agent'a soruyu sor, adımları yazdır, son mesajın metnini döndür."""
    # stream: sonucu en sonda değil, adım adım verir
    for adim in agent.stream({"messages": [("human", soru)]}, stream_mode="updates"):
        for guncelleme in adim.values():
            for mesaj in guncelleme["messages"]:
                adimi_yazdir(mesaj)
    return mesaj.content


def calistir(nobetci, soru: str) -> None:
    """Nöbetçi'yi çalıştır; süreyi, cevabı ve LangSmith bağlantısını yazdır."""
    print(f"\n[soru]   {soru}\n[model]  {MODEL} düşünüyor...")
    basla = time.time()
    with collect_runs() as kayit:
        cevap = nobetci(soru)
    print(f"[bitti]  {time.time() - basla:.0f} sn\n")
    print("CEVAP")
    print(cevap)
    print(f"\nLangSmith: {langsmith_linki(kayit)}")
