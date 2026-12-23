"""Demo 20.1 (Ders 149-153): Skill ve progressive disclosure (kademeli yükleme).

Skill = bir klasör + SKILL.md (YAML frontmatter: name, description + talimat gövdesi).
Ajanın prompt'una baştan sadece frontmatter'daki 2 satır giriyor (ad + ne zaman kullanılır).
Gövdeyi ajan ancak ihtiyaç duyunca read_file ile okuyor. 100 skill olsa da prompt şişmiyor.
Claude Code'daki skill'lerle aynı mekanizma.

İki istek:
1. "Merhaba" -> skill'e gerek yok, dosya okunmuyor.
2. PR özeti isteği -> ajan SKILL.md'yi okuyor, cevap skill'deki formatta ([SKILL:pr-ozeti]).

Çalıştır (~2-4 dk):  uv run bolum19_deep_agents/03_skill.py
"""

from pathlib import Path

import yaml
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from ortak import MODEL, akisi_yazdir, llm

KLASOR = Path(__file__).parent
SKILL = KLASOR / "skills" / "pr-ozeti" / "SKILL.md"

metin = SKILL.read_text(encoding="utf-8")
frontmatter = yaml.safe_load(metin.split("---")[1])
print(
    f"Model: {MODEL}\nSkill dosyası: {SKILL.relative_to(KLASOR.parent)} ({len(metin)} karakter)"
)
print("Prompt'a baştan giren kısım (sadece frontmatter):")
for anahtar, deger in frontmatter.items():
    print(f"  {anahtar}: {deger}")

agent = create_deep_agent(
    model=llm(),
    # Skill'ler diskteki klasörden okunuyor; ajan bu klasörü "/" olarak görüyor
    backend=FilesystemBackend(root_dir=KLASOR, virtual_mode=True),
    skills=["/skills/"],
    system_prompt="Answer in Turkish. Keep answers short.",
)

ISTEKLER = [
    "Merhaba, nasılsın?",
    "Şu değişikliği özetle: ortak.py'de ChatOllama'ya num_ctx=16384 eklendi, çünkü "
    "Tavily sonuçları 4096 token'lık varsayılan context'i doldurup soruyu kırpıyordu.",
]

for istek in ISTEKLER:
    print("\n" + "=" * 80 + f"\nİstek: {istek}\n")
    akisi_yazdir(agent, {"messages": [{"role": "user", "content": istek}]})
