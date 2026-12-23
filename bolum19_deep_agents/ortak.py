"""Bölüm 19-20 (Deep Agents) ortak ayarlar ve akış yazdırıcı.

Kursta bu bölümlerin kodu yok (19 kavramsal, 20 CLI + kaynak kod okuması). Demolar bizim;
deepagents paketinin kendisini (create_deep_agent) yerel qwen3:4b ile çalıştırıyoruz.

Deep agent = create_agent + hazır middleware'ler:
- planlama (write_todos), sanal dosya sistemi (ls, read_file, write_file, edit_file, ...),
- alt ajanlar (task), skill'ler, otomatik özetleme.
Claude Code'un mimarisiyle aynı fikir. Dönen nesne yine bir LangGraph grafı.

Not: deepagents 0.7'den beri to-do aracı varsayılan değil; TodoListMiddleware'i kendimiz ekliyoruz.
"""

import os
import time

from dotenv import load_dotenv

load_dotenv()
os.environ["LANGSMITH_PROJECT"] = "deep-agents"

from langchain_core.messages import AIMessage, ToolMessage
from langchain_ollama import ChatOllama

MODEL = os.getenv("MODEL", "qwen3:4b")
DURUM_IKON = {"pending": "⏳", "in_progress": "▶", "completed": "✅"}


def llm():
    return ChatOllama(
        model=MODEL,
        temperature=0,
        reasoning=MODEL.startswith("qwen3") or None,
        num_ctx=16384,  # deep agent'ın hazır prompt + araç şemaları ~3-5K token tutuyor
    )


def _kisa(metin, n=110) -> str:
    return " ".join(str(metin).split())[:n]


def akisi_yazdir(agent, girdi: dict, config: dict | None = None) -> dict:
    """Ajanı stream et; ana ajan ve alt ajan adımlarını okunur yaz. İstatistik döndür."""
    basla = time.perf_counter()
    ist = {"alt_ajan_okudu": 0, "ana_ajana_dondu": 0, "llm": 0, "son": ""}
    config = {"recursion_limit": 60, **(config or {})}

    for namespace, guncelleme in agent.stream(
        girdi, config, stream_mode="updates", subgraphs=True
    ):
        kim = "ALT" if namespace else "ANA"
        for dugum, deger in (guncelleme or {}).items():
            if not isinstance(deger, dict):
                continue
            mesajlar = deger.get("messages") or []
            mesajlar = getattr(mesajlar, "value", mesajlar)  # Overwrite sarmalayıcısı
            for m in mesajlar if isinstance(mesajlar, list) else []:
                t = f"[{time.perf_counter() - basla:4.0f} sn] [{kim}]"
                if isinstance(m, AIMessage):
                    ist["llm"] += 1
                    for tc in m.tool_calls:
                        a = tc["args"]
                        if tc["name"] == "write_todos":
                            print(f"{t} write_todos: plan güncellendi")
                            for td in a.get("todos", []):
                                ikon = DURUM_IKON.get(td.get("status"), "?")
                                print(f"{'':20}{ikon} {_kisa(td.get('content'), 90)}")
                        elif tc["name"] == "task":
                            print(
                                f"{t} task -> alt ajan '{a.get('subagent_type')}' görevi: "
                                f'"{_kisa(a.get("description"), 160)}"'
                            )
                        elif "file_path" in a or "path" in a:
                            yol = a.get("file_path") or a.get("path")
                            print(f"{t} {tc['name']}({yol})")
                        else:
                            print(f"{t} {tc['name']}({_kisa(a, 100)})")
                    if not m.tool_calls and m.text.strip():
                        print(f"{t} cevap: {_kisa(m.text, 160)}")
                        if not namespace:
                            ist["son"] = m.text
                elif isinstance(m, ToolMessage):
                    uzunluk = len(str(m.content))
                    if namespace:
                        ist["alt_ajan_okudu"] += uzunluk
                    elif m.name == "task":
                        ist["ana_ajana_dondu"] += uzunluk
                    print(
                        f"{t}   <- {m.name}: {uzunluk} karakter | {_kisa(m.content, 80)}"
                    )

    ist["sure"] = time.perf_counter() - basla
    print(f"\nSon cevap:\n{ist['son'].strip()}\n")
    print(f"LLM adımı: {ist['llm']} | süre: {ist['sure']:.1f} sn")
    return ist
