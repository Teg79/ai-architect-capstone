import os
import streamlit as st

from src.assistant.config import settings
from src.assistant.vectorstore import VectorStore
from src.assistant.rag import answer_question
from src.assistant.cli import ingest as cli_ingest

st.set_page_config(page_title="Educational Assistant", page_icon="🎓", layout="wide")

st.title("🎓 Personalized Educational Assistant")

with st.sidebar:
    st.header("Settings")
    sample = st.checkbox("Use sample dataset", value=False)
    drive_only = st.checkbox("Drive only", value=False)
    no_cache = st.checkbox("Ignore parse cache", value=False)
    force = st.checkbox("Rebuild index (force)", value=False)

    if st.button("Run Ingestion", type="primary"):
        with st.spinner("Ingesting data..."):
            try:
                # Call the Typer command function directly with keyword args
                cli_ingest(force=force, sample=sample, no_cache=no_cache, drive_only=drive_only)
                st.success("Ingestion completed.")
            except SystemExit as e:
                st.error(f"Ingestion failed (exit {e.code}). Check logs.")
            except Exception as e:
                st.error(f"Ingestion error: {e}")

st.subheader("Ask a question")
question = st.text_input("Your question", placeholder="What are the main topics of lecture 2?")

if st.button("Ask") and question.strip():
    with st.spinner("Retrieving and generating answer..."):
        store = VectorStore(settings.index_dir)
        store.load()
        result = answer_question(question.strip(), store, settings.top_k)
        st.markdown("### Answer")
        st.write(result["answer"]) 
        st.markdown("### Sources")
        for i, s in enumerate(result["sources"], 1):
            with st.expander(f"Source {i}: {s['source']} (score={s['score']:.3f})"):
                st.write(s["text"]) 

st.caption("Powered by Ollama gpt-oss and FAISS")
