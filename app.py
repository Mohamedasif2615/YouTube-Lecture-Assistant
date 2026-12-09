import streamlit as st
from ingest import extract_video_id, fetch_and_chunk_transcript
from index_store import index_chunks
from rag_answer import answer_question

st.set_page_config(page_title="YouTube Lecture Assistant", page_icon="🎓", layout="wide")
st.title("🎓 YouTube Lecture Assistant")
st.caption("Index any captioned YouTube lecture and ask timestamp-cited questions.")

if "video_id" not in st.session_state:
    st.session_state.video_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("1. Index a Video")
    yt_url = st.text_input("YouTube URL", placeholder="https://www.youtube.com/watch?v=...")
    if st.button("Fetch & Index Transcript", use_container_width=True):
        if not yt_url.strip():
            st.warning("Paste a YouTube URL first.")
        else:
            with st.spinner("Fetching transcript and generating embeddings..."):
                try:
                    chunks = fetch_and_chunk_transcript(yt_url.strip())
                    count = index_chunks(chunks)
                    vid = extract_video_id(yt_url.strip())
                    st.session_state.video_id = vid
                    st.session_state.messages = []
                    st.success(f"Indexed {count} chunks for video ID `{vid}`.")
                except Exception as exc:
                    st.error(f"Indexing failed: {exc}")

    st.divider()
    search_scope = st.radio(
        "Search Scope",
        options=["Current Video Only", "All Indexed Videos"],
        index=0 if st.session_state.video_id else 1,
    )
    if st.session_state.video_id:
        st.info(f"Active Video ID: `{st.session_state.video_id}`")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("View Timestamped Sources"):
                for s in msg["sources"]:
                    st.markdown(f"- **[{s['timestamp']}]({s['url']})** — {s['text'][:240]}...")

prompt = st.chat_input("Ask a question about the lecture...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    target_vid = st.session_state.video_id if search_scope == "Current Video Only" else None

    with st.chat_message("assistant"):
        with st.spinner("Searching transcript and generating answer..."):
            try:
                result = answer_question(question=prompt, video_id=target_vid, top_k=4)
                st.markdown(result["answer"])
                if result["sources"]:
                    with st.expander("View Timestamped Sources"):
                        for s in result["sources"]:
                            st.markdown(f"- **[{s['timestamp']}]({s['url']})** — {s['text'][:240]}...")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result["answer"],
                    "sources": result["sources"],
                })
            except Exception as exc:
                st.error(f"Error generating answer: {exc}")
