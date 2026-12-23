"""Demo 12 (Bölüm 10, Ders 63–64): Dokümantasyon asistanı, terminalden.

Çıktıda: modelin arama aracına verdiği sorgu (sorunu yeniden yazıyor), cevap ve
kaynak URL'leri (ToolMessage.artifact'tan; LLM'e gitmeyen ham dokümanlar).

Çalıştır:  uv run bolum10_doc_helper/02_rag_agent.py
Kendi sorun: uv run bolum10_doc_helper/02_rag_agent.py "how do I add memory to an agent?"
"""

import sys
import time

from cekirdek import run_llm

soru = sys.argv[1] if len(sys.argv) > 1 else "what are deep agents?"
print(f"Soru: {soru}")
basla = time.perf_counter()
sonuc = run_llm(soru)

print(f"\nModelin arama sorgusu: {sonuc['aramalar']}")
print("\n" + "=" * 70)
print(sonuc["answer"].strip())
print("=" * 70)
print("Kaynaklar (artifact):")
for kaynak in dict.fromkeys(d.metadata.get("source", "?") for d in sonuc["context"]):
    print(f"  - {kaynak}")
print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")
