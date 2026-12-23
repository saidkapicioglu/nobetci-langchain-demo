"""Bölüm 16 (Agentic RAG) ortak parçaları: hakemler (grader), node'lar, graf kurucu.

Kursta: graph/chains/*.py (hakemler), graph/nodes/*.py (node'lar), graph/graph.py.
Biz tek dosyada topladık ki demo dosyaları kısa kalsın.

Kurstan farklarımız:
- GPT yerine qwen3:4b; OpenAI embedding + Chroma yerine embeddinggemma + Bölüm 10'un
  hazır deposu (1297 parça LangChain dokümanı). Yeni ingestion yok.
- State'e "deneme" sayacı ekledik. Kursun grafında "cevap dokümana dayanmıyor -> tekrar
  üret" döngüsünün sınırı yok; LangGraph'ın varsayılan recursion_limit'i de 10.007.
- Cevap, sorunun dilinde (Türkçe soru -> Türkçe cevap).

Depo seçimi:  DEPO=blog  -> Bölüm 9'un kısa vektör veritabanı yazısı (hızlı yedek)
"""

import os
import time
from pathlib import Path
from typing import Literal, TypedDict

from dotenv import load_dotenv

load_dotenv()
os.environ["LANGSMITH_PROJECT"] = "agentic-rag"

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_tavily import TavilySearch
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

KOK = Path(__file__).parent.parent
MODEL = os.getenv("MODEL", "qwen3:4b")
K = int(os.getenv("K", "3"))  # kursta 4; her doküman bir hakem çağrısı demek
MAX_DENEME = 2  # kursta yok: en fazla kaç kez cevap üretilsin

DEPOLAR = {
    "dokuman": (
        KOK / "bolum10_doc_helper" / "dokuman_deposu.json",
        "LangChain and LangGraph documentation: agents, tools, models, prompts, "
        "RAG, retrievers, vector stores, LangGraph graphs, state, memory, "
        "checkpointers, interrupts, middleware and integrations",
    ),
    "blog": (
        KOK / "bolum9_rag" / "vektor_deposu.json",
        "vector databases: embeddings, similarity search, indexing and Pinecone",
    ),
}
DEPO_ADI = os.getenv("DEPO", "dokuman")
DEPO_DOSYA, DEPO_KONUSU = DEPOLAR[DEPO_ADI]

# Node adları (kursta graph/consts.py)
RETRIEVE, GRADE_DOCUMENTS, GENERATE, WEBSEARCH = (
    "retrieve",
    "grade_documents",
    "generate",
    "websearch",
)


def llm():
    return ChatOllama(
        model=MODEL,
        temperature=0,
        reasoning=MODEL.startswith("qwen3") or None,
        num_ctx=16384,  # 4000 karakterlik parçalar + cevap; varsayılan 4096 sessizce kırpar
    )


def depoyu_yukle() -> InMemoryVectorStore:
    if not DEPO_DOSYA.exists():
        raise SystemExit(
            f"Depo yok: {DEPO_DOSYA}. Önce o bölümün 01_ingestion.py'sini çalıştır."
        )
    return InMemoryVectorStore.load(
        str(DEPO_DOSYA), embedding=OllamaEmbeddings(model="embeddinggemma")
    )


# ── Sayaç ve zaman damgası (sunumda "kaç LLM çağrısı, kaçıncı saniye" göstermek için) ──
SAYAC = {"llm": 0, "t0": time.perf_counter()}


def cagir(zincir, girdi: dict):
    SAYAC["llm"] += 1
    return zincir.invoke(girdi)


def yaz(mesaj: str) -> None:
    print(f"[{time.perf_counter() - SAYAC['t0']:5.0f} sn] {mesaj}")


# ── Hakemler (grader): Pydantic şema + with_structured_output. Çıktı metin değil, nesne ──
class GradeDocuments(BaseModel):
    """Binary score for relevance check on retrieved documents."""

    binary_score: Literal["yes", "no"] = Field(
        description="Documents are relevant to the question, 'yes' or 'no'"
    )


class GradeHallucinations(BaseModel):
    """Binary score for hallucination present in generation answer."""

    binary_score: bool = Field(
        description="Answer is grounded in the facts, 'yes' or 'no'"
    )


class GradeAnswer(BaseModel):
    """Binary score to assess whether the answer addresses the question."""

    binary_score: bool = Field(
        description="Answer addresses the question, 'yes' or 'no'"
    )


class RouteQuery(BaseModel):
    """Route a user query to the most relevant datasource."""

    datasource: Literal["vectorstore", "websearch"] = Field(
        description="Given a user question choose to route it to web search or a vectorstore."
    )


def _hakem(sema, system: str, human: str):
    prompt = ChatPromptTemplate.from_messages([("system", system), ("human", human)])
    # method="json_schema": Ollama çıktıyı şemaya uymaya zorluyor (Bölüm 15'te güvenilir çalıştı)
    return prompt | llm().with_structured_output(sema, method="json_schema")


retrieval_grader = _hakem(
    GradeDocuments,
    "You are a grader assessing relevance of a retrieved document to a user question. "
    "If the document contains keyword(s) or semantic meaning related to the question, "
    "grade it as relevant. The question may be in another language than the document. "
    "Give a binary score 'yes' or 'no' to indicate whether the document is relevant.",
    "Retrieved document: \n\n {document} \n\n User question: {question}",
)

hallucination_grader = _hakem(
    GradeHallucinations,
    "You are a grader assessing whether an LLM generation is grounded in / supported by "
    "a set of retrieved facts. The generation may be in another language than the facts. "
    "Give a binary score 'yes' or 'no'. 'Yes' means that the answer is grounded in / "
    "supported by the set of facts.",
    "Set of facts: \n\n {documents} \n\n LLM generation: {generation}",
)

answer_grader = _hakem(
    GradeAnswer,
    "You are a grader assessing whether an answer addresses / resolves a question. "
    "Give a binary score 'yes' or 'no'. 'Yes' means that the answer resolves the question.",
    "User question: \n\n {question} \n\n LLM generation: {generation}",
)

question_router = _hakem(
    RouteQuery,
    "You are an expert at routing a user question to a vectorstore or web search. "
    f"The vectorstore contains {DEPO_KONUSU}. "
    "Use the vectorstore for questions on these topics. For all else, use web-search.",
    "{question}",
)

# Kursta hub.pull("rlm/rag-prompt") + bizim dil kuralımız
generation_chain = (
    ChatPromptTemplate.from_messages(
        [
            (
                "human",
                "You are an assistant for question-answering tasks. "
                "Use the following pieces of retrieved context to answer the question. "
                "If you don't know the answer, just say that you don't know. "
                "Use three sentences maximum and keep the answer concise. "
                "Answer in the same language as the question.\n"
                "Question: {question} \nContext: {context} \nAnswer:",
            )
        ]
    )
    | llm()
    | StrOutputParser()
)


def metne_cevir(docs: list[Document]) -> str:
    return "\n\n".join(d.page_content for d in docs)


def kaynak(doc: Document) -> str:
    return str(doc.metadata.get("source", "?")).replace("https://", "")[:70]


# ── State (kursta graph/state.py) ──
class GraphState(TypedDict):
    question: str
    generation: str
    web_search: bool
    documents: list[Document]
    deneme: int  # kursta yok


# ── Node'lar (kursta graph/nodes/*.py) ──
_retriever = None


def retrieve(state: GraphState):
    global _retriever
    if _retriever is None:
        _retriever = depoyu_yukle().as_retriever(search_kwargs={"k": K})
    docs = _retriever.invoke(state["question"])
    yaz(f"RETRIEVE: depodan {len(docs)} parça geldi")
    return {"documents": docs}


def grade_documents(state: GraphState):
    """Her parçayı hakeme sor; ilgisizleri at. Biri bile ilgisizse web aramasını işaretle."""
    kalan, web_search = [], False
    for d in state["documents"]:
        not_ = cagir(
            retrieval_grader,
            {"question": state["question"], "document": d.page_content},
        )
        ilgili = not_.binary_score == "yes"
        yaz(f"GRADE: {'✓ ilgili  ' if ilgili else '✗ ilgisiz '} {kaynak(d)}")
        if ilgili:
            kalan.append(d)
        else:
            web_search = True
    return {"documents": kalan, "web_search": web_search}


_tavily = None


def web_search(state: GraphState):
    global _tavily
    _tavily = _tavily or TavilySearch(max_results=3)
    sonuclar = _tavily.invoke({"query": state["question"]})["results"]
    urller = [s["url"] for s in sonuclar]
    yaz(f"WEBSEARCH: Tavily {len(sonuclar)} sonuç: {', '.join(u[:45] for u in urller)}")
    web_doc = Document(
        page_content="\n".join(s["content"] for s in sonuclar),
        metadata={"source": "web: " + " | ".join(urller)},
    )
    return {"documents": state.get("documents", []) + [web_doc]}


def generate(state: GraphState):
    deneme = state.get("deneme", 0) + 1
    cevap = cagir(
        generation_chain,
        {"context": metne_cevir(state["documents"]), "question": state["question"]},
    )
    yaz(f"GENERATE (deneme {deneme}): {' '.join(cevap.split())[:110]}...")
    return {"generation": cevap, "deneme": deneme}


# ── Karar fonksiyonları (conditional edge'ler; kursta graph/graph.py) ──
def decide_to_generate(state: GraphState) -> str:
    if state["web_search"]:
        yaz("KARAR: ilgisiz parça var -> web araması")
        return WEBSEARCH
    yaz("KARAR: hepsi ilgili -> cevap üret")
    return GENERATE


def grade_generation(state: GraphState) -> str:
    """Self-RAG: cevap dokümanlara dayanıyor mu, soruyu cevaplıyor mu?"""
    girdi = {
        "documents": metne_cevir(state["documents"]),
        "generation": state["generation"],
    }
    if not cagir(hallucination_grader, girdi).binary_score:
        sonuc = "not supported"
        yaz("HAKEM: ✗ cevap dokümanlara dayanmıyor (halüsinasyon şüphesi)")
    else:
        yaz("HAKEM: ✓ cevap dokümanlara dayanıyor")
        girdi = {"question": state["question"], "generation": state["generation"]}
        if cagir(answer_grader, girdi).binary_score:
            yaz("HAKEM: ✓ cevap soruyu karşılıyor -> END")
            return "useful"
        sonuc = "not useful"
        yaz("HAKEM: ✗ cevap soruyu karşılamıyor")
    if state["deneme"] >= MAX_DENEME:  # kursta yok
        yaz(f"SINIR: {MAX_DENEME} deneme doldu -> döngü kesildi, son cevap döndürülüyor")
        return "limit"
    yaz("-> tekrar üret" if sonuc == "not supported" else "-> web'de ara")
    return sonuc


def route_question(state: GraphState) -> str:
    rota = cagir(question_router, {"question": state["question"]}).datasource
    yaz(f"ROUTER: {'depo (RAG)' if rota == 'vectorstore' else 'web araması'}")
    return RETRIEVE if rota == "vectorstore" else WEBSEARCH


def graf_kur(seviye: Literal["crag", "adaptive"]):
    """crag: Ders 122'deki graf. adaptive: + Self-RAG hakemleri (124) + router (125)."""
    g = StateGraph(GraphState)
    g.add_node(RETRIEVE, retrieve)
    g.add_node(GRADE_DOCUMENTS, grade_documents)
    g.add_node(GENERATE, generate)
    g.add_node(WEBSEARCH, web_search)

    if seviye == "adaptive":
        # kursta set_conditional_entry_point; güncel yazımı add_conditional_edges(START, ...)
        g.add_conditional_edges(
            START, route_question, {RETRIEVE: RETRIEVE, WEBSEARCH: WEBSEARCH}
        )
    else:
        g.add_edge(START, RETRIEVE)

    g.add_edge(RETRIEVE, GRADE_DOCUMENTS)
    g.add_conditional_edges(
        GRADE_DOCUMENTS, decide_to_generate, {WEBSEARCH: WEBSEARCH, GENERATE: GENERATE}
    )
    g.add_edge(WEBSEARCH, GENERATE)

    if seviye == "adaptive":
        g.add_conditional_edges(
            GENERATE,
            grade_generation,
            {
                "useful": END,
                "not supported": GENERATE,
                "not useful": WEBSEARCH,
                "limit": END,
            },
        )
    else:
        g.add_edge(GENERATE, END)
    return g.compile()


def calistir(app, soru: str) -> dict:
    """Grafı çalıştır, node'ların yazdıklarını göster, son state'i döndür."""
    SAYAC.update(llm=0, t0=time.perf_counter())
    print(f'\nSoru: "{soru}"  (model: {MODEL}, depo: {DEPO_ADI}, k={K})\n')
    son = {}
    girdi = {"question": soru, "documents": [], "deneme": 0, "web_search": False}
    # recursion_limit: varsayılan 10.007; döngülü grafta kendin ver
    for durum in app.stream(girdi, {"recursion_limit": 15}, stream_mode="values"):
        son = durum
    print(f"\nCevap:\n{son.get('generation', '').strip()}\n")
    print("Kaynaklar: " + "; ".join(kaynak(d) for d in son.get("documents", [])))
    print(
        f"LLM çağrısı: {SAYAC['llm']} | süre: {time.perf_counter() - SAYAC['t0']:.1f} sn"
    )
    return son
