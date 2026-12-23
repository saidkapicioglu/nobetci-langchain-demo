"""Demo 18.1 (Ders 137): LLM'siz MCP istemcisi. Protokolün kendisi.

İstemci sunucuyu alt süreç olarak başlatıyor (stdio), sonra:
1. list_tools: Sunucuda hangi araçlar var, girdileri ne? (keşif, LLM'e giden şema bu)
2. call_tool: Aracı adı ve argümanlarıyla çağır, sonucu al.

Burada kararı biz veriyoruz (sabit sıra). 02'de aynı araçları LLM seçecek.
Sonuç her çalıştırmada aynı, LLM yok, birkaç saniye sürüyor.

Çalıştır:  uv run bolum18_mcp/01_mcp_istemci.py
"""

import asyncio
import json
import time
from pathlib import Path

from fastmcp import Client

SUNUCU = Path(__file__).with_name("dokuman_sunucusu.py")


async def main():
    basla = time.perf_counter()
    # .py dosyası verince stdio transport seçiliyor
    async with Client(SUNUCU) as client:
        print(f"Bağlandı ({time.perf_counter() - basla:.1f} sn): {SUNUCU.name}\n")

        print("1) list_tools: sunucu araçlarını tanıtıyor")
        for tool in await client.list_tools():
            girdiler = {
                ad: ozellik.get("type")
                for ad, ozellik in tool.input_schema["properties"].items()
            }
            print(f"   - {tool.name}{girdiler}: {tool.description.splitlines()[0]}")

        print('\n2) call_tool: dokuman_ara(sorgu="checkpointer nedir")')
        sonuc = await client.call_tool("dokuman_ara", {"sorgu": "checkpointer nedir"})
        for s in sonuc.structured_content["result"]:
            print(f"   skor {s['skor']}  {s['kaynak']}")

        ilk = sonuc.structured_content["result"][0]["kaynak"]
        print(f'\n3) call_tool: dokuman_oku(kaynak="{ilk}")')
        sayfa = await client.call_tool("dokuman_oku", {"kaynak": ilk})
        # sayfa başındaki meta satırlarını atla, ilk başlıktan göster
        metin = sayfa.data[max(sayfa.data.find(" # "), 0) :]
        print("   " + " ".join(metin.split())[:300] + "...")

        print("\nKabloda giden istek (JSON-RPC, özet):")
        print(
            "   "
            + json.dumps(
                {
                    "method": "tools/call",
                    "params": {
                        "name": "dokuman_ara",
                        "arguments": {"sorgu": "checkpointer nedir"},
                    },
                },
                ensure_ascii=False,
            )
        )
    print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")


if __name__ == "__main__":
    asyncio.run(main())
