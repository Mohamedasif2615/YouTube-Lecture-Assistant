import streamlit as st
from ingest import extract_video_id, load_transcript_chunks
from index_store import index_chunks
from rag_answer import answer_question

st.set_page_config(page_title="YouTube Lecture Assistant", page_icon="🎓", layout="wide")
st.title("🎓 YouTube Lecture Assistant")
st.caption("Index any YouTube lecture and ask timestamp-cited questions.")

st.markdown(
    """
    <style>
    .block-container { padding-top: 3.2rem; max-width: 62rem; }
    h1, h2, h3 { color: #FCD34D !important; letter-spacing: -0.01em; }
    h1 { background: linear-gradient(90deg, #FDE68A, #F59E0B); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; }
    [data-testid="stCaptionContainer"] { color: #D8C9AE !important; }
    .how b { color: #FDE68A; }
    .stButton > button {
        border: 1px solid rgba(245, 158, 11, 0.45);
        transition: background .15s ease, color .15s ease, transform .15s ease;
    }
    .stButton > button:hover {
        background: #F59E0B; color: #14100D; border-color: #F59E0B; transform: translateY(-1px);
    }
    [data-testid="stChatMessage"] {
        background: #221B16; border: 1px solid rgba(245, 158, 11, 0.14);
        border-radius: 1rem; padding: 1rem 1.15rem;
    }
    [data-testid="stChatInput"] { box-shadow: 0 0 0 1px rgba(245, 158, 11, 0.25); border-radius: 1rem; }
    [data-testid="stSidebar"] { border-right: 1px solid rgba(245, 158, 11, 0.18); }
    [data-testid="stSidebar"] h2 { font-size: 1.35rem; margin-bottom: .2rem; }
    .side-sub { color: #CDBFA3; font-size: .85rem; margin: 0 0 1.1rem; }
    .side-label { color: #F59E0B; font-size: .72rem; font-weight: 700; letter-spacing: .1em; margin: 1.4rem 0 .5rem; }
    [data-testid="stSidebar"] [data-testid="stTextInput"] input,
    [data-testid="stSidebar"] textarea {
        background: #14100D; border: 1px solid rgba(245, 158, 11, 0.25); border-radius: .75rem;
    }
    [data-testid="stSidebar"] [data-testid="stTextInput"] input:focus,
    [data-testid="stSidebar"] textarea:focus { border-color: #F59E0B; box-shadow: 0 0 0 1px #F59E0B; }
    [data-testid="stSidebar"] .stButton > button {
        background: #F59E0B; color: #14100D; font-weight: 700; border: none; padding: .6rem 1rem;
        box-shadow: 0 4px 14px rgba(245, 158, 11, 0.25);
    }
    [data-testid="stSidebar"] .stButton > button:hover { background: #FBBF24; color: #14100D; transform: translateY(-1px); }
    [data-testid="stSidebar"] [data-testid="stExpander"] {
        background: #14100D; border: 1px dashed rgba(245, 158, 11, 0.35); border-radius: .85rem;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary { font-size: .92rem; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label p { font-size: .95rem; }
    [data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {
        background: #14100D; border: 1px solid rgba(245, 158, 11, 0.18); border-radius: .85rem; padding: .7rem .9rem; gap: .5rem;
    }
    [data-testid="stSidebar"] hr { border-color: rgba(245, 158, 11, 0.15); margin: 1.2rem 0 0; }
    [data-testid="stHeader"], [data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent !important; }
    .bg-anim { position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden; }
    [data-testid="stMain"] .block-container, [data-testid="stBottom"] { position: relative; z-index: 1; }
    .bg-anim .orb { position: absolute; border-radius: 50%; filter: blur(70px); opacity: .22; }
    .bg-anim .o1 { width: 26rem; height: 26rem; background: #F59E0B; left: 22%; top: -8rem; animation: drift1 22s ease-in-out infinite alternate; }
    .bg-anim .o2 { width: 22rem; height: 22rem; background: #B45309; right: -5rem; top: 35%; animation: drift2 26s ease-in-out infinite alternate; }
    .bg-anim .o3 { width: 20rem; height: 20rem; background: #FBBF24; left: 40%; bottom: -9rem; opacity: .14; animation: drift3 30s ease-in-out infinite alternate; }
    .bg-anim .sym { position: absolute; bottom: -4rem; color: #F59E0B; opacity: 0; animation: floatup linear infinite; font-family: Fraunces, serif; }
    @keyframes drift1 { to { transform: translate(14rem, 9rem) scale(1.2); } }
    @keyframes drift2 { to { transform: translate(-16rem, -8rem) scale(1.15); } }
    @keyframes drift3 { to { transform: translate(-12rem, -10rem) scale(1.25); } }
    @keyframes floatup {
        0% { transform: translateY(0) rotate(0deg); opacity: 0; }
        12% { opacity: .22; }
        85% { opacity: .18; }
        100% { transform: translateY(-115vh) rotate(25deg); opacity: 0; }
    }
    @media (prefers-reduced-motion: reduce) { .bg-anim * { animation: none !important; } }
    .how { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: 1rem; margin: 2.2rem 0 1rem; }
    .how div {
        background: #221B16; border: 1px solid rgba(245, 158, 11, 0.16); border-radius: 1rem; padding: 1.2rem 1.25rem;
    }
    .how b { display: block; font-family: Fraunces, serif; font-size: 1.15rem; margin: .35rem 0 .3rem; }
    .how span.n { color: #F59E0B; font-weight: 700; font-size: .85rem; letter-spacing: .08em; }
    .how p { margin: 0; color: #CDBFA3; font-size: .93rem; line-height: 1.5; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="bg-anim">
      <span class="orb o1"></span><span class="orb o2"></span><span class="orb o3"></span>
      <span class="sym" style="left:30%;font-size:2.2rem;animation-duration:19s;animation-delay:0s">&#9654;</span>
      <span class="sym" style="left:46%;font-size:1.6rem;animation-duration:24s;animation-delay:6s">?</span>
      <span class="sym" style="left:60%;font-size:2.6rem;animation-duration:21s;animation-delay:2s">&#127891;</span>
      <span class="sym" style="left:72%;font-size:1.8rem;animation-duration:26s;animation-delay:10s">&#9654;</span>
      <span class="sym" style="left:84%;font-size:1.5rem;animation-duration:18s;animation-delay:4s">?</span>
      <span class="sym" style="left:38%;font-size:1.4rem;animation-duration:28s;animation-delay:13s">&#127891;</span>
    </div>
    """,
    unsafe_allow_html=True,
)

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
    st.markdown('<p class="side-sub">Add a lecture to your library.</p>', unsafe_allow_html=True)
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
    st.markdown('<div class="side-label">SEARCH SCOPE</div>', unsafe_allow_html=True)
    search_scope = st.radio(
        "Search Scope",
        label_visibility="collapsed",
        options=["Current Video Only", "All Indexed Videos"],
        index=0 if st.session_state.video_id else 1,
    )
    if st.session_state.video_id:
        st.info(f"Active Video ID: `{st.session_state.video_id}`")

if not st.session_state.messages:
    st.markdown(
        """
        <div class="how">
          <div><span class="n">STEP 1</span><b>Paste a link</b>
            <p>Drop any YouTube lecture URL into the sidebar.</p></div>
          <div><span class="n">STEP 2</span><b>Index the video</b>
            <p>The app reads the transcript and splits it into short, timestamped pieces.</p></div>
          <div><span class="n">STEP 3</span><b>Ask anything</b>
            <p>Get answers with clickable timestamps that jump to the exact moment.</p></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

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
