"""Bölüm 15 ortak kodu: kursun schemas.py + chains.py + tool_executor.py dosyaları.

Kurstan farkımız:
  ChatOpenAI -> ChatOllama (qwen3:4b), num_ctx=16384 (arama sonuçları birikiyor)
  TavilySearch(max_results=5) -> 2 (küçük modelin context'i dolmasın)
  tool_choice Ollama'da yok sayılıyor: model aracı çağırmazsa yedek yol olarak
  with_structured_output (json_schema) kullanılıyor ve tool call elle kuruluyor.
"""

import datetime
import os
import uuid
from typing import List

from dotenv import load_dotenv

load_dotenv()
os.environ["LANGSMITH_PROJECT"] = "reflexion-agent"

from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import StructuredTool
from langchain_ollama import ChatOllama
from langchain_tavily import TavilySearch
from langgraph.prebuilt import ToolNode
from pydantic import BaseModel, Field, ValidationError

MODEL = os.getenv("MODEL", "qwen3:4b")


# ---------------- schemas.py: LLM'in çıktı sözleşmesi ----------------
class Reflection(BaseModel):
    missing: str = Field(description="Critique of what is missing.")
    superfluous: str = Field(description="Critique of what is superfluous")


class AnswerQuestion(BaseModel):
    """Answer the question."""

    answer: str = Field(description="~250 word detailed answer to the question.")
    reflection: Reflection = Field(description="Your reflection on the initial answer.")
    search_queries: List[str] = Field(
        description="1-3 search queries for researching improvements to address the critique of your current answer."
    )


class ReviseAnswer(AnswerQuestion):  # kalıtım: önceki alanlar + kaynaklar
    """Revise your original answer to your question."""

    references: List[str] = Field(
        description="Citations motivating your updated answer."
    )


# ---------------- chains.py ----------------
llm = ChatOllama(
    model=MODEL,
    temperature=0,
    reasoning=MODEL.startswith("qwen3") or None,
    num_ctx=16384,
)

actor_prompt_template = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are expert researcher.
Current time: {time}

1. {first_instruction}
2. Reflect and critique your answer. Be severe to maximize improvement.
3. Recommend search queries to research information and improve your answer.""",
        ),
        MessagesPlaceholder(variable_name="messages"),
        (
            "system",
            "Answer the user's question above using the required format."
            " Call the {tool_name} tool with your answer.",
        ),
    ]
).partial(time=lambda: datetime.datetime.now().isoformat())

first_instruction = "Provide a detailed ~250 word answer."
revise_instructions = """Revise your previous answer using the new information.
    - You should use the previous critique to add important information to your answer.
        - You MUST include numerical citations in your revised answer to ensure it can be verified.
        - Add a "References" section to the bottom of your answer (which does not count towards the word limit). In form of:
            - [1] https://example.com
            - [2] https://example.com
    - You should use the previous critique to remove superfluous information from your answer and make SURE it is not more than 250 words.
"""


def _zincir(sema: type[BaseModel], talimat: str):
    prompt = actor_prompt_template.partial(
        first_instruction=talimat, tool_name=sema.__name__
    )
    # Kursta: llm.bind_tools([sema], tool_choice=sema.__name__) -> Ollama tool_choice'u yok sayar
    arac_ile = prompt | llm.bind_tools([sema])
    yedek = prompt | llm.with_structured_output(sema, method="json_schema")

    def calistir(girdi: dict) -> tuple[AIMessage, str]:
        cevap = arac_ile.invoke(girdi)
        for tc in cevap.tool_calls:
            if tc["name"] != sema.__name__:
                continue
            try:
                sema.model_validate(tc["args"])  # argümanlar şemaya uyuyor mu?
                return cevap, "function calling"
            except ValidationError:
                # Küçük model aracı çağırıp alan adlarını uydurabiliyor
                # (ilk denemede missing/superfluous yerine "critique" yazdı)
                break
        # Yedek yol: Ollama'nın format=json_schema özelliği şemaya uymayı garanti eder.
        # Sonucu ToolNode'un anlayacağı bir tool call'a çeviriyoruz; graf aynen çalışır.
        nesne = yedek.invoke(girdi)
        tool_call = {
            "name": sema.__name__,
            "args": nesne.model_dump(),
            "id": f"call_{uuid.uuid4().hex[:12]}",
            "type": "tool_call",
        }
        return AIMessage(content="", tool_calls=[tool_call]), "yedek: structured output"

    return calistir


first_responder = _zincir(AnswerQuestion, first_instruction)
revisor = _zincir(ReviseAnswer, revise_instructions)


# ---------------- tool_executor.py ----------------
tavily_tool = TavilySearch(max_results=2)


def run_queries(search_queries: list[str], **kwargs):
    """Run the generated queries."""
    return tavily_tool.batch([{"query": query} for query in search_queries])


# Aynı fonksiyon iki adla araç: LLM "AnswerQuestion"/"ReviseAnswer" aracını çağırınca
# ToolNode bu fonksiyonu çalıştırır; **kwargs answer/reflection gibi alanları yutar.
execute_tools = ToolNode(
    [
        StructuredTool.from_function(run_queries, name=AnswerQuestion.__name__),
        StructuredTool.from_function(run_queries, name=ReviseAnswer.__name__),
    ]
)


def kelime(metin: str) -> int:
    return len(metin.split())
