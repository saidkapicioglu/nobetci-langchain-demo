"""Nöbetçi demo sitesinin yerel sunucusu. Ek paket gerektirmez.

Siteyi aç:        uv run nobetci/site/sunucu.py          -> http://localhost:8010
Kayıt al:         uv run nobetci/site/sunucu.py --kaydet 1 2
                  (onay soran aşama iki kez çalışır: onay ve ret)

Sunucu, seçilen aşamanın betiğini terminaldekiyle aynı şekilde çalıştırır ve
çıktısını satır satır tarayıcıya gönderir. Sadece bu bilgisayardan erişilir.
"""

import json
import os
import queue
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from asamalar import ASAMALAR

SITE = Path(__file__).parent
NOBETCI = SITE.parent
KAYITLAR = SITE / "kayitlar"
PORT = int(os.getenv("PORT", "8010"))
SORU = "Ödeme servisi (odeme-api) 5 dakikadır 500 hatası dönüyor. Ne yapayım?"
IZINLI_HOST = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}

HAZIR = {a["no"]: a for a in ASAMALAR if "betik" in a}
kilit = threading.Lock()  # aynı anda tek çalıştırma: yerel model tek iş yapabiliyor
calisan: subprocess.Popen | None = None
arac_sunucusu: subprocess.Popen | None = None  # 7. aşamanın MCP sunucusu
dinleyen: queue.Queue | None = None  # o an çalışan aşamanın satır kuyruğu


def mcp_baslat() -> None:
    """MCP sunucusu kapalıysa aç ve hazır olmasını bekle. Site kapanınca o da kapanır."""
    global arac_sunucusu

    def acik() -> bool:
        with socket.socket() as s:
            return s.connect_ex(("127.0.0.1", 8020)) == 0

    if acik():
        return
    arac_sunucusu = subprocess.Popen(
        [sys.executable, "-W", "ignore", str(NOBETCI / "mcp_sunucu.py")],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
    )

    def oku(surec=arac_sunucusu):
        for satir in surec.stdout:
            if dinleyen:
                dinleyen.put(satir.rstrip("\n"))

    threading.Thread(target=oku, daemon=True).start()
    for _ in range(60):
        if acik() or arac_sunucusu.poll() is not None:
            return
        time.sleep(0.5)


def baslat(no: int, soru: str, ikinci: bool = False) -> subprocess.Popen:
    asama = HAZIR[no]
    if asama.get("mcp"):
        mcp_baslat()
    komut = [sys.executable, "-W", "ignore", str(NOBETCI / asama["betik"]), soru]
    if ikinci:
        komut = ["dotnet", "run", str(NOBETCI / asama["ikinci"]["betik"])]
    return subprocess.Popen(
        komut,
        cwd=NOBETCI.parent,
        env={**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"},
        stdin=subprocess.PIPE,  # 4. aşama onay bekliyor: cevabı buradan alır
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
    )


def durdur(surec: subprocess.Popen) -> None:
    if surec.poll() is None:
        surec.terminate()
        try:
            surec.wait(timeout=3)
        except subprocess.TimeoutExpired:
            surec.kill()


def yaz(surec: subprocess.Popen, cevap: str) -> None:
    """Terminalde klavyeden cevap yazıp Enter'a basmanın karşılığı."""
    surec.stdin.write(cevap + "\n")
    surec.stdin.flush()


def satirlar(surec: subprocess.Popen):
    """Çıktıyı satır satır verir. Satır gelmezse saniyede bir None verir."""
    global dinleyen
    kuyruk = dinleyen = queue.Queue()  # MCP sunucusunun satırları da buraya düşer

    def oku():
        for satir in surec.stdout:
            kuyruk.put(satir.rstrip("\n"))
        kuyruk.put(surec)  # bitti işareti

    threading.Thread(target=oku, daemon=True).start()
    while True:
        try:
            deger = kuyruk.get(timeout=1)
        except queue.Empty:
            yield None
            continue
        if deger is surec:
            return
        yield deger


def ollama_acik() -> bool:
    try:
        with urllib.request.urlopen("http://localhost:11434/api/version", timeout=1):
            return True
    except OSError:
        return False


def kayit_oku(no: int) -> dict | None:
    yol = KAYITLAR / f"asama{no}.json"
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else None


def sayfa_verisi() -> dict:
    asamalar = []
    for a in ASAMALAR:
        dosyalar = [
            {**d, "icerik": (NOBETCI / d["ad"]).read_text(encoding="utf-8")}
            for d in a.get("dosyalar", [])
        ]
        asamalar.append(
            {
                **a,
                "hazir": "betik" in a,
                "dosyalar": dosyalar,
                "kayit": kayit_oku(a["no"]),
            }
        )
    return {"soru": SORU, "ollama": ollama_acik(), "asamalar": asamalar}


class Istek(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def yanit(self, kod: int, govde: bytes, tur: str) -> None:
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(govde)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(govde)

    def json(self, kod: int, veri) -> None:
        self.yanit(
            kod,
            json.dumps(veri, ensure_ascii=False).encode(),
            "application/json; charset=utf-8",
        )

    def izinli(self) -> bool:
        """Başka bir web sitesi tarayıcı üzerinden bu sunucuya iş yaptıramasın."""
        koken = self.headers.get("Origin")
        return self.headers.get("Host") in IZINLI_HOST and (
            koken is None or koken.removeprefix("http://") in IZINLI_HOST
        )

    def do_GET(self):
        if not self.izinli():
            return self.json(403, {"hata": "izin yok"})
        if self.path == "/":
            return self.yanit(
                200, (SITE / "index.html").read_bytes(), "text/html; charset=utf-8"
            )
        if self.path == "/api/asamalar":
            return self.json(200, sayfa_verisi())
        self.json(404, {"hata": "bulunamadı"})

    def do_POST(self):
        if not self.izinli() or self.headers.get("Content-Type") != "application/json":
            return self.json(403, {"hata": "izin yok"})
        try:
            veri = json.loads(
                self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}"
            )
        except ValueError:
            return self.json(400, {"hata": "istek okunamadı"})
        if self.path == "/api/durdur":
            if calisan:
                durdur(calisan)
            return self.json(200, {"tamam": True})
        if self.path == "/api/girdi":
            if veri.get("cevap") not in ("e", "h"):
                return self.json(400, {"hata": "Cevap e ya da h olmalı."})
            try:
                yaz(calisan, veri["cevap"])
            except (AttributeError, OSError):  # çalışan yok ya da az önce bitti
                return self.json(409, {"hata": "Bekleyen bir çalıştırma yok."})
            return self.json(200, {"tamam": True})
        if self.path == "/api/calistir":
            return self.calistir(veri)
        self.json(404, {"hata": "bulunamadı"})

    def calistir(self, veri: dict) -> None:
        global calisan
        no, soru = veri.get("no"), str(veri.get("soru") or "").strip()[:500] or SORU
        if no not in HAZIR:
            return self.json(400, {"hata": "Bu aşama henüz hazır değil."})
        ikinci = veri.get("ikinci") is True and "ikinci" in HAZIR[no]
        if calisan:
            durdur(
                calisan
            )  # yeni çalıştırma eskisinin yerine geçer (sayfa yenilendiyse gibi)
        if not kilit.acquire(timeout=6):
            return self.json(
                409, {"hata": "Önceki çalıştırma kapanamadı. Tekrar dene."}
            )
        surec = None
        try:
            surec = calisan = baslat(no, soru, ikinci)
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            for satir in satirlar(surec):
                self.gonder({"satir": satir} if satir is not None else {"bekle": True})
            self.gonder({"bitti": surec.wait()})
        except (BrokenPipeError, ConnectionResetError):
            pass  # sayfa kapandı
        finally:
            if surec:
                durdur(surec)
            calisan = None
            kilit.release()

    def gonder(self, olay: dict) -> None:
        self.wfile.write((json.dumps(olay, ensure_ascii=False) + "\n").encode())
        self.wfile.flush()


def dinle(no: int, cevap: str, soru: str) -> list:
    """Aşamayı gerçekten çalıştırır, onay sorarsa verilen cevabı yazar, çıktıyı zamanlarıyla döndürür."""
    basla, olaylar, surec = time.time(), [], baslat(no, soru)
    for satir in satirlar(surec):
        if satir is not None:
            olaylar.append([round(time.time() - basla, 1), satir])
            print(satir)
            if satir.startswith("[onay]"):
                yaz(surec, cevap)
    if surec.wait() != 0 or not any(s == "CEVAP" for _, s in olaylar):
        sys.exit(f"Aşama {no} hata verdi, kayıt alınmadı.")
    return olaylar


def kaydet(no: int) -> None:
    """Kayıttan oynatmak için saklar. Onay soran aşamada ret yolunu da ayrıca çalıştırır."""
    soru = HAZIR[no].get("soru", SORU)
    olaylar, ret = dinle(no, "e", soru), []
    if any(s.startswith("[onay]") for _, s in olaylar):
        ret = dinle(no, "h", soru)
        ret = ret[
            1 + next(i for i, (_, s) in enumerate(ret) if s.startswith("[onay]")) :
        ]
    # Kendi sorusu olan aşamada "önceki aşama ne demişti?" için onu da aynı soruyla çalıştır
    onceki = [s for _, s in dinle(no - 1, "h", soru)] if soru != SORU else []
    KAYITLAR.mkdir(exist_ok=True)
    kayit = {
        "tarih": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "soru": soru,
        "olaylar": olaylar,
        "ret": ret,
        "onceki": onceki,
    }
    (KAYITLAR / f"asama{no}.json").write_text(
        json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8"
    )


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit())  # finally çalışsın
    try:
        if sys.argv[1:2] == ["--kaydet"]:
            for n in map(int, sys.argv[2:]):
                kaydet(n)
        else:
            print(f"Nöbetçi: http://localhost:{PORT}", flush=True)
            ThreadingHTTPServer(("127.0.0.1", PORT), Istek).serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if arac_sunucusu:
            durdur(arac_sunucusu)
