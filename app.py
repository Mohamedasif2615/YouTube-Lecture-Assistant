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
    .bg-anim .orb { position: absolute; border-radius: 50%; filter: blur(70px); opacity: .13; }
    .bg-anim .o1 { width: 26rem; height: 26rem; background: #2F6F9F; left: 22%; top: -8rem; animation: drift1 22s ease-in-out infinite alternate; }
    .bg-anim .o2 { width: 22rem; height: 22rem; background: #1F4E6B; right: -5rem; top: 35%; animation: drift2 26s ease-in-out infinite alternate; }
    .bg-anim .o3 { width: 20rem; height: 20rem; background: #3B8F9B; left: 40%; bottom: -9rem; opacity: .09; animation: drift3 30s ease-in-out infinite alternate; }
    .bg-anim .sym { position: absolute; bottom: -4rem; color: #8FB8D6; opacity: 0; animation: floatup linear infinite; font-family: Fraunces, serif; }
    .bg-anim .grid { position: absolute; inset: -50px; opacity: .5;
        background-image: radial-gradient(rgba(143, 184, 214, .16) 1px, transparent 1px); background-size: 34px 34px;
        mask-image: radial-gradient(ellipse at 55% 45%, #000 0%, transparent 72%);
        -webkit-mask-image: radial-gradient(ellipse at 55% 45%, #000 0%, transparent 72%);
        animation: gridmove 40s linear infinite; }
    .bg-anim .star { position: absolute; width: 3px; height: 3px; border-radius: 50%; background: #CFE3F2; opacity: 0; animation: twinkle ease-in-out infinite; }
    .bg-anim .ring { position: absolute; border: 1px solid rgba(143, 184, 214, .22); border-radius: 50%; animation: spin linear infinite; }
    .bg-anim .ring::after { content: ""; position: absolute; top: -4px; left: 50%; width: 7px; height: 7px; border-radius: 50%; background: #8FB8D6; opacity: .6; }
    .bg-anim .wave { position: absolute; left: 50%; bottom: 0; display: flex; align-items: flex-end; gap: 7px; height: 6rem; transform: translateX(-50%); opacity: .5; }
    .bg-anim .wave i { width: 4px; height: 100%; border-radius: 4px; background: linear-gradient(#8FB8D6, rgba(143,184,214,0)); transform-origin: bottom; animation: eq ease-in-out infinite alternate; }
    @keyframes gridmove { to { transform: translate(34px, 34px); } }
    @keyframes twinkle { 0%, 100% { opacity: 0; transform: scale(.6); } 50% { opacity: .75; transform: scale(1.4); } }
    @keyframes spin { to { transform: rotate(360deg); } }
    @keyframes eq { from { transform: scaleY(.12); } to { transform: scaleY(1); } }
    @keyframes drift1 { to { transform: translate(14rem, 9rem) scale(1.2); } }
    @keyframes drift2 { to { transform: translate(-16rem, -8rem) scale(1.15); } }
    @keyframes drift3 { to { transform: translate(-12rem, -10rem) scale(1.25); } }
    @keyframes floatup {
        0% { transform: translateY(0) rotate(0deg); opacity: 0; }
        12% { opacity: .14; }
        85% { opacity: .1; }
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
      <span class="grid"></span>
      <span class="star" style="left:54%;top:42%;animation-duration:3s;animation-delay:4.3s"></span><span class="star" style="left:85%;top:23%;animation-duration:3s;animation-delay:0.4s"></span><span class="star" style="left:75%;top:74%;animation-duration:5s;animation-delay:4.8s"></span><span class="star" style="left:31%;top:32%;animation-duration:7s;animation-delay:3.2s"></span><span class="star" style="left:59%;top:26%;animation-duration:3s;animation-delay:1.6s"></span><span class="star" style="left:27%;top:86%;animation-duration:5s;animation-delay:4.8s"></span><span class="star" style="left:48%;top:25%;animation-duration:5s;animation-delay:1.7s"></span><span class="star" style="left:71%;top:15%;animation-duration:7s;animation-delay:2.0s"></span><span class="star" style="left:73%;top:68%;animation-duration:4s;animation-delay:1.1s"></span><span class="star" style="left:84%;top:39%;animation-duration:3s;animation-delay:5.7s"></span><span class="star" style="left:94%;top:42%;animation-duration:3s;animation-delay:5.5s"></span><span class="star" style="left:97%;top:43%;animation-duration:7s;animation-delay:1.2s"></span><span class="star" style="left:78%;top:80%;animation-duration:5s;animation-delay:2.6s"></span><span class="star" style="left:44%;top:33%;animation-duration:5s;animation-delay:1.6s"></span><span class="star" style="left:29%;top:14%;animation-duration:3s;animation-delay:2.8s"></span><span class="star" style="left:59%;top:70%;animation-duration:7s;animation-delay:3.9s"></span><span class="star" style="left:67%;top:22%;animation-duration:4s;animation-delay:0.4s"></span><span class="star" style="left:49%;top:85%;animation-duration:6s;animation-delay:1.7s"></span><span class="star" style="left:69%;top:59%;animation-duration:7s;animation-delay:1.9s"></span><span class="star" style="left:95%;top:29%;animation-duration:5s;animation-delay:0.6s"></span><span class="star" style="left:31%;top:33%;animation-duration:5s;animation-delay:4.6s"></span><span class="star" style="left:54%;top:19%;animation-duration:5s;animation-delay:5.6s"></span><span class="star" style="left:61%;top:62%;animation-duration:3s;animation-delay:0.3s"></span><span class="star" style="left:34%;top:40%;animation-duration:5s;animation-delay:0.1s"></span><span class="star" style="left:60%;top:45%;animation-duration:4s;animation-delay:4.7s"></span><span class="star" style="left:76%;top:83%;animation-duration:3s;animation-delay:1.8s"></span><span class="star" style="left:48%;top:60%;animation-duration:5s;animation-delay:0.8s"></span><span class="star" style="left:72%;top:80%;animation-duration:4s;animation-delay:2.0s"></span>
      <span class="ring" style="width:22rem;height:22rem;right:6%;top:8%;animation-duration:60s"></span>
      <span class="ring" style="width:14rem;height:14rem;left:30%;bottom:14%;animation-duration:42s;animation-direction:reverse"></span>
      <span class="wave"><i style="animation-duration:0.91s;animation-delay:-0.1s"></i><i style="animation-duration:1.10s;animation-delay:-1.6s"></i><i style="animation-duration:1.34s;animation-delay:-0.6s"></i><i style="animation-duration:1.02s;animation-delay:-2.0s"></i><i style="animation-duration:1.41s;animation-delay:-0.4s"></i><i style="animation-duration:0.97s;animation-delay:-0.1s"></i><i style="animation-duration:1.10s;animation-delay:-1.4s"></i><i style="animation-duration:1.08s;animation-delay:-0.1s"></i><i style="animation-duration:1.49s;animation-delay:-0.5s"></i><i style="animation-duration:2.10s;animation-delay:-0.2s"></i><i style="animation-duration:1.54s;animation-delay:-1.5s"></i><i style="animation-duration:1.39s;animation-delay:-2.0s"></i><i style="animation-duration:1.47s;animation-delay:-0.5s"></i><i style="animation-duration:1.39s;animation-delay:-0.1s"></i><i style="animation-duration:1.41s;animation-delay:-0.5s"></i><i style="animation-duration:1.97s;animation-delay:-1.7s"></i><i style="animation-duration:1.50s;animation-delay:-0.1s"></i><i style="animation-duration:1.21s;animation-delay:-0.5s"></i><i style="animation-duration:1.15s;animation-delay:-0.5s"></i><i style="animation-duration:1.94s;animation-delay:-0.3s"></i><i style="animation-duration:0.96s;animation-delay:-1.9s"></i><i style="animation-duration:1.58s;animation-delay:-2.0s"></i><i style="animation-duration:1.38s;animation-delay:-1.8s"></i><i style="animation-duration:1.68s;animation-delay:-1.6s"></i><i style="animation-duration:1.79s;animation-delay:-1.0s"></i><i style="animation-duration:1.01s;animation-delay:-0.4s"></i><i style="animation-duration:1.95s;animation-delay:-1.8s"></i><i style="animation-duration:2.01s;animation-delay:-0.7s"></i><i style="animation-duration:1.69s;animation-delay:-1.6s"></i><i style="animation-duration:1.67s;animation-delay:-1.6s"></i><i style="animation-duration:1.53s;animation-delay:-1.3s"></i><i style="animation-duration:1.72s;animation-delay:-0.5s"></i><i style="animation-duration:2.01s;animation-delay:-1.9s"></i><i style="animation-duration:0.99s;animation-delay:-1.9s"></i><i style="animation-duration:2.05s;animation-delay:-1.3s"></i><i style="animation-duration:0.95s;animation-delay:-1.8s"></i><i style="animation-duration:1.05s;animation-delay:-1.9s"></i><i style="animation-duration:1.70s;animation-delay:-0.1s"></i><i style="animation-duration:1.10s;animation-delay:-1.3s"></i><i style="animation-duration:1.58s;animation-delay:-1.5s"></i></span>
      <span class="orb o1"></span><span class="orb o2"></span><span class="orb o3"></span>
      <span class="sym" style="left:30%;font-size:2.2rem;animation-duration:19s;animation-delay:0s">&#9654;</span>
      <span class="sym" style="left:46%;font-size:1.6rem;animation-duration:24s;animation-delay:6s">?</span>
      <span class="sym" style="left:60%;font-size:2.6rem;animation-duration:21s;animation-delay:2s">&#127891;</span>
      <span class="sym" style="left:72%;font-size:1.8rem;animation-duration:26s;animation-delay:10s">&#9654;</span>
      <span class="sym" style="left:84%;font-size:1.5rem;animation-duration:18s;animation-delay:4s">?</span>
      <span class="sym" style="left:38%;font-size:1.4rem;animation-duration:28s;animation-delay:13s">&#127891;</span>
      <span class="sym" style="left:52%;font-size:2rem;animation-duration:23s;animation-delay:8s">&#128218;</span>
      <span class="sym" style="left:66%;font-size:1.7rem;animation-duration:27s;animation-delay:15s">&#128161;</span>
      <span class="sym" style="left:78%;font-size:1.9rem;animation-duration:22s;animation-delay:11s">&#128172;</span>
      <span class="sym" style="left:90%;font-size:1.5rem;animation-duration:25s;animation-delay:17s">&#128218;</span>
      <span class="sym" style="left:25%;font-size:1.6rem;animation-duration:29s;animation-delay:9s">&#128161;</span>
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
