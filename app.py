import streamlit as st
from ingest import extract_video_id, load_transcript_chunks
from index_store import index_chunks
from rag_answer import answer_question

st.set_page_config(page_title="YouTube Lecture Assistant", page_icon="🎓", layout="wide")
st.title("🎓 YouTube Lecture Assistant")
st.caption("Index any captioned YouTube lecture and ask timestamp-cited questions.")

if "video_id" not in st.session_state:
    st.session_state.video_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "show_manual" not in st.session_state:
    st.session_state.show_manual = False


def index_video(url: str, pasted: str | None = None) -> None:
    """Fetch (or parse) the transcript, index it, and report the result in the sidebar."""
    with st.spinner("Getting the transcript and generating embeddings (long videos can take a minute)..."):
        try:
            chunks, method = load_transcript_chunks(url, pasted_transcript=pasted)
            count = index_chunks(chunks)
            vid = extract_video_id(url)
            st.session_state.video_id = vid
            st.session_state.messages = []
            st.session_state.show_manual = False
            st.success(f"Indexed {count} chunks for video ID `{vid}` using {method}.")
        except Exception as exc:
            st.session_state.show_manual = True
            st.error(f"Indexing failed: {exc}")
            st.info("You can also paste the transcript yourself in the box below.")

with st.sidebar:
    st.header("1. Index a Video")
    yt_url = st.text_input("YouTube URL", placeholder="https://www.youtube.com/watch?v=...")
    if st.button("Fetch & Index Transcript", use_container_width=True):
        if not yt_url.strip():
            st.warning("Paste a YouTube URL first.")
        else:
            index_video(yt_url.strip())

    with st.expander("Or paste the transcript yourself", expanded=st.session_state.show_manual):
        st.caption(
            "On YouTube, open the video, click ...more, then Show transcript, and copy it "
            "with its times (for example 0:03 Welcome...). The URL above is still needed."
        )
        pasted_text = st.text_area("Transcript", height=160, label_visibility="collapsed")
        if st.button("Index pasted transcript", use_container_width=True):
            if not yt_url.strip() or not pasted_text.strip():
                st.warning("Add the YouTube URL and the transcript text first.")
            else:
                index_video(yt_url.strip(), pasted_text)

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
