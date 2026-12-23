"""Ortak araç sunucusu (MCP). Log, deploy ve runbook okumayı her uygulamaya açar.

Çalıştır:  uv run nobetci/mcp_sunucu.py      -> http://127.0.0.1:8020/mcp

.NET karşılığı: bu fonksiyonları controller'a taşıyıp API yapmak. Farkı: istemci,
hangi araçların olduğunu ve nasıl çağrılacağını sunucunun kendisinden öğrenir.
"""

import os

from fastmcp import FastMCP
from fastmcp.server.middleware import Middleware

from araclar import deploy_oku, log_oku
from runbook import RUNBOOKLAR, runbook_ara as en_yakin_parcalar

PORT = 8020
URL = f"http://127.0.0.1:{PORT}/mcp"

sunucu = FastMCP("nobetci-araclari")


@sunucu.tool
def log_ara(servis: str) -> str:
    """Bir servisin son loglarını getirir. servis: servis adı, örnek: siparis-api"""
    return log_oku(servis)


@sunucu.tool
def son_deploylar(servis: str) -> str:
    """Bir servisin son deploy'larını saat ve sürümle getirir. servis: servis adı, örnek: siparis-api"""
    return deploy_oku(servis)


@sunucu.tool
def runbook_ara(sorun: str) -> str:
    """Soruna anlamca en yakın runbook'un tamamını getirir. sorun: hatanın kısa tarifi"""
    kaynak = en_yakin_parcalar(sorun)[0].metadata["kaynak"]
    return (RUNBOOKLAR / kaynak).read_text(encoding="utf-8")


# Rollback bilerek burada yok: sunucu sadece okuma araçlarını paylaşıyor.
# Sistemi değiştiren iş, insan onayı alan Nöbetçi'nin içinde kaldı.


class IstekYaz(Middleware):
    """Her araç çağrısını terminale yazar (ASP.NET'teki logging middleware gibi)."""

    async def on_call_tool(self, context, call_next):
        istek = context.message
        girdi = str(next(iter(istek.arguments.values()), "")).splitlines()[0][:60]
        print(f"[sunucu] {istek.name} çağrıldı: {girdi}", flush=True)
        return await call_next(context)


sunucu.add_middleware(IstekYaz())

if __name__ == "__main__":
    print(f"[sunucu] Araç sunucusu hazır: {URL}", flush=True)
    # stateless: her istek tek başına yeterli, oturum tutulmaz (REST API gibi)
    sunucu.run(
        "http",
        host="127.0.0.1",
        port=PORT,
        stateless_http=True,
        json_response=True,
        show_banner=False,
        log_level="error",
    )
