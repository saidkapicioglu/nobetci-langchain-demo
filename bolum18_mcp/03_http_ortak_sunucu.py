"""Demo 18.3 (Ders 139-140): Aynı sunucu, HTTP üzerinden, birden çok istemci.

stdio: Her istemci sunucuyu kendi alt süreci olarak başlatıyor (yerel, tek kullanıcı).
Streamable HTTP: Sunucu bir kez ayağa kalkıyor, herkes URL ile bağlanıyor (ekip / bulut).
Araç kodu hiç değişmedi; sadece transport değişti.

Bu demo sunucuyu HTTP modunda arka planda başlatıyor, iki istemciyi aynı anda bağlayıp
farklı sorular sorduruyor, sonra sunucuyu kapatıyor. LLM yok, ~10-20 sn.

Çalıştır:  uv run bolum18_mcp/03_http_ortak_sunucu.py
"""

import asyncio
import socket
import subprocess
import sys
import time
from pathlib import Path

from fastmcp import Client

SUNUCU = Path(__file__).with_name("dokuman_sunucusu.py")
URL = "http://127.0.0.1:8765/mcp"


def port_acik_mi() -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", 8765)) == 0


async def istemci(ad: str, sorgu: str):
    async with Client(URL) as client:  # URL verince HTTP transport seçiliyor
        sonuc = await client.call_tool("dokuman_ara", {"sorgu": sorgu, "adet": 2})
        for s in sonuc.structured_content["result"]:
            print(f"   [{ad}] '{sorgu}' -> skor {s['skor']}  {s['kaynak']}")


async def main():
    basla = time.perf_counter()
    sunucu = subprocess.Popen(
        [sys.executable, str(SUNUCU), "http"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        while not port_acik_mi():
            if sunucu.poll() is not None:
                raise SystemExit("Sunucu başlayamadı (port 8765 dolu olabilir).")
            await asyncio.sleep(0.3)
        print(f"Sunucu HTTP'de hazır ({time.perf_counter() - basla:.1f} sn): {URL}\n")

        print("İki istemci aynı anda bağlanıyor:")
        await asyncio.gather(
            istemci("istemci-A", "how to add memory to an agent"),
            istemci("istemci-B", "araç (tool) nasıl tanımlanır"),
        )
    finally:
        sunucu.terminate()
        sunucu.wait()
    print(f"\nSunucu kapatıldı. süre: {time.perf_counter() - basla:.1f} sn")


if __name__ == "__main__":
    asyncio.run(main())
