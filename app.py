import html
import time

import streamlit as st
from ingest import extract_video_id, load_transcript_chunks
from index_store import index_chunks, video_is_indexed
from rag_answer import answer_question
from ui_helpers import fetch_video_title, linkify_timestamps

st.set_page_config(page_title="YouTube Lecture Assistant", page_icon="🎓", layout="wide")
st.title("🎓 YouTube Lecture Assistant")
st.caption("Index any YouTube lecture and ask timestamp-cited questions.")

st.markdown(
    """
    <style>
    .block-container { padding-top: 2rem; max-width: 62rem; }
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
        background: rgba(34, 27, 22, 0.55); border: 1px solid rgba(245, 158, 11, 0.14);
        border-radius: 1rem; padding: 1rem 1.15rem; backdrop-filter: blur(6px);
    }
    [data-testid="stChatMessage"] li { line-height: 1.65; margin-bottom: .35rem; }
    [data-testid="stChatMessage"] p { line-height: 1.65; }
    [data-testid="stChatMessage"] a {
        color: #FBBF24 !important; background: rgba(245, 158, 11, 0.12); border: 1px solid rgba(245, 158, 11, 0.4);
        border-radius: .45rem; padding: 0 .35rem; text-decoration: none; font-weight: 600; font-size: .88em; white-space: nowrap;
    }
    [data-testid="stChatMessage"] a:hover { background: #F59E0B; color: #14100D !important; }
    [data-testid="stChatInput"] textarea { caret-color: #F59E0B; }
    [data-testid="stChatInput"] button { color: #F59E0B; }
    .st-key-pills .stButton > button {
        background: rgba(34, 27, 22, 0.7); border: 1px solid rgba(245, 158, 11, 0.35); color: #FDE68A;
        border-radius: 999px; font-size: .85rem; padding: .3rem .95rem; white-space: nowrap;
    }
    .st-key-pills .stButton > button:hover { background: #F59E0B; color: #14100D; }
    .vid-card { border: 1px solid rgba(245, 158, 11, 0.45); background: rgba(245, 158, 11, 0.07); border-radius: .85rem;
        padding: .7rem .9rem; margin-top: .8rem; display: flex; align-items: center; justify-content: space-between; gap: .6rem; }
    .vid-card small { display: block; color: #F59E0B; font-weight: 700; letter-spacing: .08em; font-size: .68rem; }
    .vid-card code { font-size: .85rem; color: #FDE68A; background: transparent; padding: 0; }
    .vid-card a { color: #F59E0B; text-decoration: none; font-weight: 700; font-size: .8rem; border: 1px solid rgba(245,158,11,.5);
        border-radius: .5rem; padding: .15rem .5rem; white-space: nowrap; }
    .vid-card a:hover { background: #F59E0B; color: #14100D; }
    [data-testid="stSidebar"] [data-testid="stVideo"], [data-testid="stSidebar"] iframe { border-radius: .85rem; border: 1px solid rgba(245, 158, 11, 0.3); margin-top: .9rem; }
    .vid-thumb { display: block; width: 100%; border-radius: .85rem; border: 1px solid rgba(245, 158, 11, 0.3); margin-top: .9rem; }
    .vid-title { color: #FEF3C7; font-weight: 600; font-size: .92rem; line-height: 1.35; margin: .5rem 0 1rem; }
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
    .bg-anim .net { position: absolute; right: 3%; bottom: 8%; width: 26rem; max-width: 40vw; opacity: .55; animation: netfloat 14s ease-in-out infinite alternate; }
    .bg-anim .net line { stroke: rgba(143, 184, 214, .22); stroke-width: 1; stroke-dasharray: 4 6; animation: flow 3s linear infinite; }
    .bg-anim .net circle { fill: #8FB8D6; animation: nodepulse 3.2s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
    .bg-anim .aibadge { position: absolute; left: 36%; top: 34%; padding: .35rem .8rem; border: 1px solid rgba(143, 184, 214, .35); border-radius: .7rem;
        color: #A9CDE6; font: 700 1.1rem Inter, sans-serif; letter-spacing: .12em; opacity: .5; box-shadow: 0 0 24px rgba(79, 160, 220, .35);
        animation: badge 7s ease-in-out infinite alternate; }
    @keyframes flow { to { stroke-dashoffset: -20; } }
    @keyframes nodepulse { 0%, 100% { opacity: .35; transform: scale(.8); } 50% { opacity: 1; transform: scale(1.5); } }
    @keyframes netfloat { to { transform: translateY(-1.4rem); } }
    @keyframes badge { from { transform: translate(0, 0); } to { transform: translate(5rem, 3rem); } }
    @keyframes gridmove { to { transform: translate(34px, 34px); } }
    @keyframes twinkle { 0%, 100% { opacity: 0; transform: scale(.6); } 50% { opacity: .75; transform: scale(1.4); } }
    @keyframes spin { to { transform: rotate(360deg); } }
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
      <svg class="net" viewBox="0 0 410 330" xmlns="http://www.w3.org/2000/svg"><line x1="40" y1="60" x2="150" y2="30" style="animation-delay:-1.9s"/><line x1="40" y1="60" x2="150" y2="95" style="animation-delay:-0.9s"/><line x1="40" y1="60" x2="150" y2="165" style="animation-delay:-3.9s"/><line x1="40" y1="60" x2="150" y2="235" style="animation-delay:-0.4s"/><line x1="40" y1="60" x2="150" y2="300" style="animation-delay:-3.2s"/><line x1="40" y1="130" x2="150" y2="30" style="animation-delay:-2.2s"/><line x1="40" y1="130" x2="150" y2="95" style="animation-delay:-0.3s"/><line x1="40" y1="130" x2="150" y2="165" style="animation-delay:-3.0s"/><line x1="40" y1="130" x2="150" y2="235" style="animation-delay:-0.2s"/><line x1="40" y1="130" x2="150" y2="300" style="animation-delay:-2.6s"/><line x1="40" y1="200" x2="150" y2="30" style="animation-delay:-0.4s"/><line x1="40" y1="200" x2="150" y2="95" style="animation-delay:-0.5s"/><line x1="40" y1="200" x2="150" y2="165" style="animation-delay:-2.5s"/><line x1="40" y1="200" x2="150" y2="235" style="animation-delay:-5.0s"/><line x1="40" y1="200" x2="150" y2="300" style="animation-delay:-0.7s"/><line x1="40" y1="270" x2="150" y2="30" style="animation-delay:-1.3s"/><line x1="40" y1="270" x2="150" y2="95" style="animation-delay:-3.8s"/><line x1="40" y1="270" x2="150" y2="165" style="animation-delay:-5.7s"/><line x1="40" y1="270" x2="150" y2="235" style="animation-delay:-3.5s"/><line x1="40" y1="270" x2="150" y2="300" style="animation-delay:-2.4s"/><line x1="150" y1="30" x2="260" y2="60" style="animation-delay:-5.9s"/><line x1="150" y1="30" x2="260" y2="130" style="animation-delay:-0.3s"/><line x1="150" y1="30" x2="260" y2="200" style="animation-delay:-5.2s"/><line x1="150" y1="30" x2="260" y2="270" style="animation-delay:-1.7s"/><line x1="150" y1="95" x2="260" y2="60" style="animation-delay:-0.9s"/><line x1="150" y1="95" x2="260" y2="130" style="animation-delay:-0.7s"/><line x1="150" y1="95" x2="260" y2="200" style="animation-delay:-1.9s"/><line x1="150" y1="95" x2="260" y2="270" style="animation-delay:-4.9s"/><line x1="150" y1="165" x2="260" y2="60" style="animation-delay:-1.1s"/><line x1="150" y1="165" x2="260" y2="130" style="animation-delay:-3.5s"/><line x1="150" y1="165" x2="260" y2="200" style="animation-delay:-3.8s"/><line x1="150" y1="165" x2="260" y2="270" style="animation-delay:-2.2s"/><line x1="150" y1="235" x2="260" y2="60" style="animation-delay:-3.3s"/><line x1="150" y1="235" x2="260" y2="130" style="animation-delay:-0.4s"/><line x1="150" y1="235" x2="260" y2="200" style="animation-delay:-0.4s"/><line x1="150" y1="235" x2="260" y2="270" style="animation-delay:-1.2s"/><line x1="150" y1="300" x2="260" y2="60" style="animation-delay:-4.1s"/><line x1="150" y1="300" x2="260" y2="130" style="animation-delay:-2.6s"/><line x1="150" y1="300" x2="260" y2="200" style="animation-delay:-1.9s"/><line x1="150" y1="300" x2="260" y2="270" style="animation-delay:-3.5s"/><line x1="260" y1="60" x2="370" y2="110" style="animation-delay:-2.7s"/><line x1="260" y1="60" x2="370" y2="190" style="animation-delay:-1.8s"/><line x1="260" y1="130" x2="370" y2="110" style="animation-delay:-4.8s"/><line x1="260" y1="130" x2="370" y2="190" style="animation-delay:-4.2s"/><line x1="260" y1="200" x2="370" y2="110" style="animation-delay:-1.5s"/><line x1="260" y1="200" x2="370" y2="190" style="animation-delay:-3.4s"/><line x1="260" y1="270" x2="370" y2="110" style="animation-delay:-3.2s"/><line x1="260" y1="270" x2="370" y2="190" style="animation-delay:-5.3s"/><circle cx="40" cy="60" r="5" style="animation-delay:-2.9s"/><circle cx="40" cy="130" r="5" style="animation-delay:-1.2s"/><circle cx="40" cy="200" r="5" style="animation-delay:-3.9s"/><circle cx="40" cy="270" r="5" style="animation-delay:-0.5s"/><circle cx="150" cy="30" r="5" style="animation-delay:-1.7s"/><circle cx="150" cy="95" r="5" style="animation-delay:-3.0s"/><circle cx="150" cy="165" r="5" style="animation-delay:-0.6s"/><circle cx="150" cy="235" r="5" style="animation-delay:-2.0s"/><circle cx="150" cy="300" r="5" style="animation-delay:-0.2s"/><circle cx="260" cy="60" r="5" style="animation-delay:-2.7s"/><circle cx="260" cy="130" r="5" style="animation-delay:-3.1s"/><circle cx="260" cy="200" r="5" style="animation-delay:-2.3s"/><circle cx="260" cy="270" r="5" style="animation-delay:-3.5s"/><circle cx="370" cy="110" r="5" style="animation-delay:-1.3s"/><circle cx="370" cy="190" r="5" style="animation-delay:-2.8s"/></svg>
      <span class="aibadge">AI</span>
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
      <span class="sym" style="left:20%;font-size:1.8rem;animation-duration:20s;animation-delay:3s">&#10022;</span>
      <span class="sym" style="left:44%;font-size:2.1rem;animation-duration:24s;animation-delay:12s">&#10022;</span>
      <span class="sym" style="left:70%;font-size:1.6rem;animation-duration:21s;animation-delay:7s">&#129302;</span>
      <span class="sym" style="left:93%;font-size:1.9rem;animation-duration:26s;animation-delay:1s">&#10022;</span>
      <span class="sym" style="left:25%;font-size:1.6rem;animation-duration:29s;animation-delay:9s">&#128161;</span>
    </div>
    """,
    unsafe_allow_html=True,
)

if "video_id" not in st.session_state:
    st.session_state.video_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "video_title" not in st.session_state:
    st.session_state.video_title = None
if "show_manual" not in st.session_state:
    st.session_state.show_manual = False


def index_video(url: str, pasted: str | None = None) -> None:
    """Fetch (or parse) the transcript, index it, and report the result in the sidebar."""
    started = time.time()
    bar = st.progress(0.05, text="Getting the transcript...")

    def on_progress(done: int, total: int) -> None:
        bar.progress(0.1 + 0.7 * done / total, text=f"Transcribing the video: {done}/{total} parts done")

    with st.spinner("Working..."):
        try:
            vid = extract_video_id(url)
            if pasted is None and video_is_indexed(vid):  # already in the library: skip the slow steps
                st.session_state.video_id = vid
                st.session_state.video_title = fetch_video_title(vid)
                st.session_state.messages = []
                st.session_state.show_manual = False
                bar.empty()
                st.success(f"Video `{vid}` was already indexed, so it is ready to use.")
                return
            chunks, method = load_transcript_chunks(url, pasted_transcript=pasted, progress=on_progress)
            bar.progress(0.85, text="Creating embeddings...")
            count = index_chunks(chunks)
            bar.empty()
            st.session_state.video_id = vid
            st.session_state.video_title = fetch_video_title(vid)
            st.session_state.messages = []
            st.session_state.show_manual = False
            st.success(f"Indexed {count} chunks for video ID `{vid}` using {method} in {time.time() - started:.0f}s.")
        except Exception as exc:
            bar.empty()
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

    if st.session_state.video_id:
        _vid = st.session_state.video_id
        st.video(f"https://www.youtube.com/watch?v={_vid}")
        st.markdown(f'<p class="vid-title">{html.escape(st.session_state.video_title or "Active lecture")}</p>', unsafe_allow_html=True)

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
        st.markdown(
            f'<div class="vid-card"><div><small>ACTIVE VIDEO ID</small><code>{html.escape(st.session_state.video_id)}</code></div>'
            f'<a href="https://youtu.be/{html.escape(st.session_state.video_id)}" target="_blank" rel="noopener">YouTube &#8599;</a></div>',
            unsafe_allow_html=True,
        )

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

QUICK_ACTIONS = [
    ("📝 Summarize key topics", "Summarize the key topics covered in this lecture."),
    ("⏱ Jump to neural networks", "Where does the lecture discuss neural networks? Give the timestamps."),
    ("❓ Quiz me on this lecture", "Quiz me on this lecture with 5 short questions, then give the answers."),
]
with st.container(key="pills"):
    pill_cols = st.columns([1, 1, 1, 0.6])
    for col, (label, question) in zip(pill_cols, QUICK_ACTIONS):
        if col.button(label, key=f"pill_{label}"):
            st.session_state.pending_prompt = question

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])  # timestamps were already turned into links when saved
        if msg.get("sources"):
            with st.expander("View Timestamped Sources"):
                for s in msg["sources"]:
                    st.markdown(f"- **[{s['timestamp']}]({s['url']})** — {s['text'][:240]}...")

prompt = st.chat_input("Ask a question about the lecture...") or st.session_state.pop("pending_prompt", None)
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    target_vid = st.session_state.video_id if search_scope == "Current Video Only" else None

    with st.chat_message("assistant"):
        with st.spinner("Searching transcript and generating answer..."):
            try:
                result = answer_question(question=prompt, video_id=target_vid, top_k=4)
                answer_md = linkify_timestamps(result["answer"], result["sources"], target_vid)
                st.markdown(answer_md)
                if result["sources"]:
                    with st.expander("View Timestamped Sources"):
                        for s in result["sources"]:
                            st.markdown(f"- **[{s['timestamp']}]({s['url']})** — {s['text'][:240]}...")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer_md,
                    "sources": result["sources"],
                })
            except Exception as exc:
                st.error(f"Error generating answer: {exc}")
