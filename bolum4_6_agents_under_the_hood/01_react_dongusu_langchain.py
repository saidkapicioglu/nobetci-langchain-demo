"""Demo 5 (Bölüm 5, Ders 28–31): ReAct döngüsünü create_agent OLMADAN, elle yazmak.

Katman 1: Döngüyü biz yazıyoruz, ama LangChain parçalarını kullanıyoruz
(@tool, init_chat_model, bind_tools, SystemMessage/HumanMessage/ToolMessage).
create_agent (Bölüm 3) içeride buna çok benzer bir şey yapıyor.

Senaryo: e-ticaret asistanı. "Altın indirimle laptop kaça?"
  1. tur: LLM -> get_product_price(laptop)          -> 1299.99
  2. tur: LLM -> apply_discount(1299.99, gold)      -> 1000.99
  3. tur: LLM -> araç çağırmıyor, son cevap

Çalıştır:  uv run bolum4_6_agents_under_the_hood/01_react_dongusu_langchain.py
Model değiştir (Ders 31):
           MODEL=gemma3:270m uv run bolum4_6_agents_under_the_hood/01_react_dongusu_langchain.py
"""

import os
import sys
import time

from dotenv import load_dotenv

load_dotenv()
os.environ["LANGSMITH_PROJECT"] = "agents-under-the-hood"

from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langsmith import traceable
from ollama import ResponseError

MAX_ITERATIONS = 10
MODEL = os.getenv("MODEL", "qwen3:4b")  # kursta qwen3:1.7b

SYSTEM_PROMPT = (
    "You are a helpful shopping assistant. "
    "You have access to a product catalog tool and a discount tool.\n\n"
    "STRICT RULES — you must follow these exactly:\n"
    "1. NEVER guess or assume any product price. "
    "You MUST call get_product_price first to get the real price.\n"
    "2. Only call apply_discount AFTER you have received a price from "
    "get_product_price. Pass the exact price returned by get_product_price "
    "— do NOT pass a made-up number.\n"
    "3. NEVER calculate discounts yourself using math. "
    "Always use the apply_discount tool.\n"
    "4. If the user does not specify a discount tier, "
    "ask them which tier to use — do NOT assume one."
)


# --- Araçlar: @tool şemayı docstring + type hint'lerden otomatik üretir ---


@tool
def get_product_price(product: str) -> float:
    """Look up the price of a product in the catalog."""
    print(f"    >> araç çalıştı: get_product_price(product={product!r})")
    prices = {"laptop": 1299.99, "headphones": 149.95, "keyboard": 89.50}
    return prices.get(product, 0)


@tool
def apply_discount(price: float, discount_tier: str) -> float:
    """Apply a discount tier to a price and return the final price.
    Available tiers: bronze, silver, gold."""
    print(
        f"    >> araç çalıştı: apply_discount(price={price}, discount_tier={discount_tier!r})"
    )
    discount_percentages = {"bronze": 5, "silver": 12, "gold": 23}
    discount = discount_percentages.get(discount_tier, 0)
    return round(price * (1 - discount / 100), 2)


# --- Agent döngüsü (ReAct) ---


@traceable(name="LangChain Agent Loop")
def run_agent(question: str):
    tools = [get_product_price, apply_discount]
    tools_dict = {
        t.name: t for t in tools
    }  # LLM'in söylediği isim -> çalıştırılacak fonksiyon

    # Model değiştirmek = bu string'i değiştirmek ("openai:gpt-5" gibi)
    # reasoning=True: qwen3'ün düşünme metni cevaba karışmasın.
    # Düşünme modu olmayan modellerde (gemma3 gibi) açılırsa Ollama hata veriyor.
    reasoning = True if MODEL.startswith("qwen3") else None
    llm = init_chat_model(f"ollama:{MODEL}", temperature=0, reasoning=reasoning)
    llm_with_tools = llm.bind_tools(tools)  # her istekte araç şemaları da gönderilir

    print(f"Soru: {question}  (model: {MODEL})")
    print("=" * 60)

    messages = [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=question)]

    for iteration in range(1, MAX_ITERATIONS + 1):
        print(f"\n--- Tur {iteration} ---")

        # THOUGHT: LLM ne yapacağına karar verir (araç mı, cevap mı)
        ai_message = llm_with_tools.invoke(messages)
        tool_calls = ai_message.tool_calls

        # Araç çağrısı yoksa: son cevap, döngüden çık
        if not tool_calls:
            print(f"\nSon cevap: {ai_message.content}")
            return ai_message.content

        # ACTION: sadeleştirmek için sadece ilk araç çağrısını işliyoruz
        tool_call = tool_calls[0]
        tool_name = tool_call.get("name")
        tool_args = tool_call.get("args", {})
        tool_call_id = tool_call.get("id")
        print(f"  [LLM'in seçtiği araç] {tool_name} {tool_args}")

        tool_to_use = tools_dict.get(tool_name)
        if tool_to_use is None:
            raise ValueError(f"Tool '{tool_name}' not found")

        # OBSERVATION: aracı LLM değil, BİZİM kodumuz çalıştırır
        observation = tool_to_use.invoke(tool_args)
        print(f"  [araç sonucu] {observation}")

        # Hafıza (scratchpad): kararı ve sonucu geçmişe ekle, LLM bir sonraki turda görsün
        messages.append(ai_message)
        messages.append(
            ToolMessage(content=str(observation), tool_call_id=tool_call_id)
        )

    print("HATA: MAX_ITERATIONS doldu, son cevap gelmedi")
    return None


if __name__ == "__main__":
    soru = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "What is the price of a laptop after applying a gold discount?"
    )
    basla = time.perf_counter()
    try:
        run_agent(soru)
    except ResponseError as hata:
        # Ör. gemma3:270m: "does not support tools". Model değişti, kod aynı; ama model yetersiz
        print(f"\nMODEL HATASI ({MODEL}): {hata.error}")
    print(f"\nsüre: {time.perf_counter() - basla:.1f} sn")
