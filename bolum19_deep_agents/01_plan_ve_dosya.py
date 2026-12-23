"""Demo 19.1 (Ders 144-145, 148): Deep agent planlıyor ve dosyaya yazıyor.

Sığ (shallow) agent: soru -> araç -> cevap. Uzun işte yolunu kaybediyor, her şey context'te.
Deep agent iki hazır araçla bunu çözüyor:
- write_todos: Önce planı yazıyor, her adımı bitirince işaretliyor (Claude Code'daki to-do listesi).
- Dosya sistemi (write_file, read_file, ...): Ara sonuçları context yerine dosyaya koyuyor.

Backend bir arayüz (.NET'teki IFileProvider gibi):
- FilesystemBackend: Dosyalar gerçekten diske yazılıyor (bolum19_deep_agents/calisma/).
- StateBackend: Dosyalar graf state'inde, bellekte duruyor (argv: bellek).

Çalıştır (~2-5 dk):  uv run bolum19_deep_agents/01_plan_ve_dosya.py
Bellekte:           uv run bolum19_deep_agents/01_plan_ve_dosya.py bellek
"""

import shutil
import sys
from pathlib import Path

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend, StateBackend
from langchain.agents.middleware import TodoListMiddleware
from ortak import MODEL, akisi_yazdir, llm

BELLEK = len(sys.argv) > 1 and sys.argv[1] == "bellek"
CALISMA = Path(__file__).with_name("calisma")

GOREV = (
    "Üç adımda çalış: "
    "(1) /notlar/langchain.md dosyasına LangChain'i bir .NET developer'ına anlatan "
    "3 maddelik kısa bir not yaz. "
    "(2) Bu dosyayı oku ve tek cümlelik özetini /notlar/ozet.md dosyasına yaz. "
    "(3) Bana iki dosyanın adını ve özeti söyle."
)

SYSTEM_PROMPT = (
    "Her zaman önce write_todos ile planını yaz ve her adımı bitirince listeyi güncelle. "
    "Türkçe ve kısa yaz."
)

if BELLEK:
    backend = StateBackend()
else:
    shutil.rmtree(CALISMA, ignore_errors=True)  # her çalıştırma temiz başlasın
    CALISMA.mkdir()
    # virtual_mode=True: ajan sadece bu klasörü "/" olarak görüyor, dışına çıkamıyor
    backend = FilesystemBackend(root_dir=CALISMA, virtual_mode=True)

agent = create_deep_agent(
    model=llm(),
    system_prompt=SYSTEM_PROMPT,
    middleware=[TodoListMiddleware()],  # 0.7+: to-do artık varsayılan değil
    backend=backend,
)
print(f"Tip: {type(agent).__name__} (yine bir LangGraph grafı) | model: {MODEL}")
print(f"Backend: {type(backend).__name__}\n\nGörev: {GOREV}\n")

ist = akisi_yazdir(agent, {"messages": [{"role": "user", "content": GOREV}]})

if not BELLEK:
    print(f"\nDiskte gerçekten ne var ({CALISMA.name}/):")
    for dosya in sorted(CALISMA.rglob("*")):
        if dosya.is_file():
            print(f"  {dosya.relative_to(CALISMA)}  ({dosya.stat().st_size} bayt)")
