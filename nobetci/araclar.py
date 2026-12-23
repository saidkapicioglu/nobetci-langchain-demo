"""Nöbetçi'nin araçları. Normal Python fonksiyonları; @tool onları modele tanıtır.

Veriler sahte: nobetci/veri/ klasöründeki metin dosyaları. Gerçek projede burada
log sistemine ve deploy aracına giden API çağrıları olurdu.
"""

import re
from pathlib import Path

from langchain_core.tools import tool

VERI = Path(__file__).parent / "veri"


def _satirlar(dosya: str, servis: str) -> str:
    satirlar = (VERI / dosya).read_text(encoding="utf-8").splitlines()
    bulunan = [s for s in satirlar if servis in s]
    return "\n".join(bulunan) or f"{servis} için kayıt yok."


# Asıl okuma işi. 7. aşama bu ikisinin yerine MCP sunucusuna giden sürümü koyuyor
def log_oku(servis: str) -> str:
    return _satirlar("loglar.txt", servis)


def deploy_oku(servis: str) -> str:
    return _satirlar("deploylar.txt", servis)


@tool
def log_ara(servis: str) -> str:
    """Bir servisin son loglarını getirir. servis: servis adı, örnek: siparis-api"""
    return log_oku(servis)


@tool
def son_deploylar(servis: str) -> str:
    """Bir servisin son deploy'larını saat ve sürümle getirir. servis: servis adı, örnek: siparis-api"""
    return deploy_oku(servis)


# Aşağıdakiler @tool DEĞİL: model bunları göremez ve isteyemez, sadece kodumuz çağırır.
def onceki_surum(servis: str) -> str | None:
    """Deploy kayıtlarından bir önceki sürümü bulur. Kayıt yoksa None."""
    surumler = re.findall(r"\bv\d+\.\d+\.\d+\b", deploy_oku(servis))
    return surumler[-2] if len(surumler) > 1 else None


def rollback_yap(servis: str, surum: str) -> str:
    """Rollback'in sahtesi: hiçbir sisteme dokunmaz, sonrasında oluşacak logları döndürür."""
    return _satirlar("rollback_sonrasi.txt", servis)


def oncesi_ve_sonrasi(servis: str) -> str:
    """Rollback öncesi ve sonrası loglar, iki bölüm halinde. Rapor bunlarla karşılaştırılır."""
    return (
        f"ROLLBACK ÖNCESİ\n{log_oku(servis)}\n\n"
        f"ROLLBACK SONRASI\n{_satirlar('rollback_sonrasi.txt', servis)}"
    )


def hata_mesaji(soru: str) -> str | None:
    """Soruda adı geçen servisin logundaki son hata mesajı, aynen. Hata yoksa None."""
    servis = re.search(r"\w+-api", soru)
    loglar = log_oku(servis[0]) if servis else ""
    mesajlar = re.findall(r"ERROR \d+ \w+ \S+ (.+)", loglar)
    return mesajlar[-1] if mesajlar else None
