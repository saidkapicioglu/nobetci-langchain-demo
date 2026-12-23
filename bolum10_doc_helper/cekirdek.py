"""Bölüm 10 (Ders 63): Dokümantasyon asistanının çekirdeği (kursta backend/core.py).

RAG agent: create_agent + tek araç (retrieve_context). Ne zaman arama yapacağına LLM karar veriyor.
Eğitmenin notu: Bu "RAG agent" yaklaşımını production'da kullanmıyor (Ders 51, 67);
doküman soru-cevap için 2-step ya da hybrid RAG öneriyor.
"""

from typing import Any

from ayarlar import depoyu_yukle, llm
from langchain.agents import create_agent
from langchain.messages import ToolMessage
from langchain.tools import tool

vectorstore = depoyu_yukle()
model = llm()


@tool(response_format="content_and_artifact")
def retrieve_context(query: str):
    """Retrieve relevant documentation to help answer user queries about LangChain."""
    retrieved_docs = vectorstore.as_retriever(search_kwargs={"k": 4}).invoke(query)
    serialized = "\n\n".join(
        f"Source: {doc.metadata.get('source', 'Unknown')}\n\nContent: {doc.page_content}"
        for doc in retrieved_docs
    )
    # content_and_artifact: (LLM'e giden metin, uygulamaya kalan ham dokümanlar)
    # Ham dokümanlar LLM'e GİTMİYOR; kaynakları göstermek için ToolMessage.artifact'ta duruyor
    return serialized, retrieved_docs


SYSTEM_PROMPT = (
    "You are a helpful AI assistant that answers questions about LangChain documentation. "
    "You have access to a tool that retrieves relevant documentation. "
    "Use the tool to find relevant information before answering questions. "
    "Always cite the sources you use in your answers. "
    "If you cannot find the answer in the retrieved documentation, say so. "
    # Kurstan farkımız: ekip Türkçe sorabilsin diye cevap dili soruyu takip ediyor
    "Always answer in the same language as the user's question "
    "(for example, a Turkish question gets a Turkish answer). "
    "Keep code, API names and URLs unchanged."
)

agent = create_agent(model, tools=[retrieve_context], system_prompt=SYSTEM_PROMPT)


def run_llm(query: str) -> dict[str, Any]:
    """Soruyu cevapla; cevap + kullanılan kaynak dokümanları döndür."""
    response = agent.invoke({"messages": [{"role": "user", "content": query}]})
    answer = response["messages"][-1].content

    # Kaynakları ToolMessage'ların artifact'ından topla (LLM'e gitmeyen kısım)
    context_docs = []
    aramalar = []
    for message in response["messages"]:
        if getattr(message, "tool_calls", None):
            aramalar += [c["args"].get("query", "") for c in message.tool_calls]
        if isinstance(message, ToolMessage) and isinstance(message.artifact, list):
            context_docs.extend(message.artifact)

    return {"answer": answer, "context": context_docs, "aramalar": aramalar}
