"""Demo 13 (Bölüm 10, Ders 65): Dokümantasyon asistanının Streamlit arayüzü.

Çalıştır:  uv run streamlit run bolum10_doc_helper/03_arayuz.py
Tarayıcıda http://localhost:8501 açılır.
"""

import streamlit as st
from cekirdek import run_llm

st.set_page_config(page_title="LangChain Doküman Asistanı", layout="centered")
st.title("LangChain Doküman Asistanı")
st.caption(
    "Yerel model + yerel vektör deposu. Cevaplar LangChain dokümanından, kaynaklarıyla."
)

with st.sidebar:
    if st.button("Sohbeti temizle", use_container_width=True):
        st.session_state.pop("messages", None)
        st.rerun()

# Streamlit her etkileşimde script'i baştan çalıştırır; sohbet session_state'te durur
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "LangChain dokümanıyla ilgili bir soru sor.",
            "sources": [],
        }
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("Kaynaklar"):
                for s in msg["sources"]:
                    st.markdown(f"- {s}")

if prompt := st.chat_input("Soru sor…"):
    st.session_state.messages.append({"role": "user", "content": prompt, "sources": []})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner(
            "Dokümanda aranıyor ve cevap yazılıyor… (yerel model, ~1–2 dk)"
        ):
            result = run_llm(prompt)
        answer = result["answer"].strip() or "(Cevap gelmedi.)"
        sources = list(
            dict.fromkeys(d.metadata.get("source", "?") for d in result["context"])
        )
        st.markdown(answer)
        if sources:
            with st.expander("Kaynaklar"):
                for s in sources:
                    st.markdown(f"- {s}")
    st.session_state.messages.append(
        {"role": "assistant", "content": answer, "sources": sources}
    )
