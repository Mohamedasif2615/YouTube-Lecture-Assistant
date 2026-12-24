import html
import os
import time
import uuid

import streamlit as st
import streamlit.components.v1 as components
from auth import check_login, load_demo, load_users
from ingest import extract_video_id, load_transcript_chunks
from index_store import index_chunks, library_videos, video_is_indexed
from rag_answer import answer_question
from ui_helpers import fetch_video_info, format_duration, linkify_timestamps, time_ago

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
    [data-testid="stChatInput"] { box-shadow: 0 0 0 1px rgba(245, 158, 11, 0.25); border-radius: 1rem; }
    [data-testid="stSidebar"] { background: #171512; border-right: 1px solid rgba(245, 158, 11, 0.14); }
    [data-testid="stSidebarContent"] { padding-left: 0; padding-right: 0; }
    [data-testid="stSidebarUserContent"] { padding: 1.25rem 1.25rem 1.5rem; }
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: .85rem; }
    [data-testid="stSidebar"] h2 { font-size: 1.45rem; margin: 0; padding: 0; letter-spacing: -0.01em; }
    .side-sub { color: #A89F90; font-size: .84rem; margin: -.35rem 0 .2rem; }
    .side-label { color: #A89F90; font-size: .7rem; font-weight: 700; letter-spacing: .12em; margin: .3rem 0 -.1rem; }
    .side-label b { color: #eab308; font-weight: 700; }
    [data-testid="stSidebar"] [data-testid="stTextInput"] label p {
        color: #A89F90; font-size: .7rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
    }
    [data-testid="stSidebar"] [data-testid="stTextInput"] input {
        background: #1F1B17; border: 1px solid rgba(245, 158, 11, 0.2); border-radius: 10px;
        text-overflow: ellipsis; white-space: nowrap; overflow: hidden; padding-right: 2.4rem; color: #F5F2EB;
    }
    [data-testid="stSidebar"] textarea {
        background: #1F1B17; border: 1px solid rgba(245, 158, 11, 0.2); border-radius: 10px;
    }
    [data-testid="stSidebar"] [data-testid="stTextInput"] input:focus,
    [data-testid="stSidebar"] textarea:focus { border-color: #eab308; box-shadow: 0 0 0 1px #eab308; }
    .st-key-urlbox { position: relative; }
    .st-key-clear_url { position: absolute !important; right: 6px; bottom: 6px; width: auto !important; z-index: 3; }
    .st-key-clear_url button {
        min-height: 0; width: 28px; height: 28px; padding: 0; background: transparent !important;
        border: none !important; color: #A89F90 !important; box-shadow: none !important; border-radius: 8px;
    }
    .st-key-clear_url button:hover { color: #eab308 !important; background: rgba(245, 158, 11, 0.12) !important; transform: none; }
    [data-testid="stSidebar"] .stButton > button {
        background: #1F1B17; color: #F5F2EB; border: 1px solid rgba(245, 158, 11, 0.22); border-radius: 10px;
        font-weight: 600; padding: .5rem .9rem; box-shadow: none;
    }
    [data-testid="stSidebar"] .stButton > button:hover { background: #2A241E; border-color: rgba(245, 158, 11, 0.5); color: #FEF3C7; transform: none; }
    .st-key-fetch .stButton > button {
        background: #eab308; color: #14120f; font-weight: 700; border: none; border-radius: 10px; padding: .65rem 1rem;
        transition: filter .15s ease, transform .15s ease;
    }
    .st-key-fetch .stButton > button:hover { background: #eab308; color: #14120f; filter: brightness(1.05); transform: translateY(-1px); }
    .st-key-fetch .stButton > button p { font-weight: 700; font-size: .92rem; white-space: nowrap; }
    .status-card { margin-bottom: .85rem; background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(52, 211, 153, 0.28); border-radius: 12px; padding: .75rem .9rem; color: #a7f3d0; }
    .status-card .pill { display: inline-flex; align-items: center; gap: .3rem; font-size: .68rem; font-weight: 700; letter-spacing: .08em;
        background: rgba(52, 211, 153, 0.18); border: 1px solid rgba(52, 211, 153, 0.35); border-radius: 999px; padding: .1rem .55rem; }
    .status-card p { margin: .5rem 0 0; font-size: .84rem; line-height: 1.5; color: #a7f3d0; }
    .status-card code { background: rgba(0,0,0,.25); color: #d1fae5; padding: 0 .3rem; border-radius: .3rem; font-size: .8rem; }
    .st-key-vidcard { background: #1E1A16; border: 1px solid rgba(245, 158, 11, 0.16); border-radius: 14px; overflow: hidden; gap: 0 !important; }
    .st-key-vidcard iframe { border: 0; display: block; width: 100%; height: auto !important; aspect-ratio: 16 / 9; }
    .st-key-vidcard [data-testid="stVerticalBlock"] { gap: 0; }
    .st-key-vidcard [data-testid="stElementContainer"] { height: auto !important; min-height: 0 !important; flex: 0 0 auto !important; }
    .vid-meta { padding: .75rem .9rem .85rem; }
    .vid-title { color: #F5F2EB; font-weight: 500; font-size: .93rem; line-height: 1.35; margin: 0;
        display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
    .vid-sub { color: #8F8677; font-size: .75rem; margin: .4rem 0 0; }
    .st-key-library .stButton > button { justify-content: flex-start; text-align: left; font-size: .82rem; font-weight: 500; padding: .4rem .7rem; }
    .st-key-library .stButton > button > div { justify-content: flex-start; width: 100%; }
    .st-key-library .stButton > button p { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .st-key-library .stButton > button[kind="primary"], .st-key-library .active-lib button { border-color: #eab308; color: #FDE68A; }
    [data-testid="stSidebar"] [data-testid="stExpander"] { background: #1A1713; border: 1px dashed rgba(245, 158, 11, 0.3); border-radius: 10px; }
    [data-testid="stSidebar"] [data-testid="stRadio"] { width: 100%; }
    [data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {
        width: 100%; box-sizing: border-box; background: #1A1713; border: 1px solid rgba(245, 158, 11, 0.16); border-radius: 10px; padding: .7rem .9rem; gap: .5rem;
    }
    [data-testid="stSidebar"] hr { border-color: rgba(245, 158, 11, 0.12); margin: .2rem 0; }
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
    .st-key-login { background: rgba(34, 27, 22, 0.6); border: 1px solid rgba(245, 158, 11, 0.2); border-radius: 16px;
        padding: 1.6rem 1.5rem 1.4rem; backdrop-filter: blur(6px); }
    .st-key-login [data-testid="stForm"] { border: none; padding: 0; }
    .st-key-login input { background: #1F1B17; border: 1px solid rgba(245, 158, 11, 0.22); border-radius: 10px; color: #F5F2EB; }
    .st-key-login input:focus { border-color: #eab308; box-shadow: 0 0 0 1px #eab308; }
    .st-key-login label p { color: #A89F90; font-size: .72rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
    .st-key-login [data-testid="stFormSubmitButton"] button {
        background: #eab308; color: #14120f; font-weight: 700; border: none; border-radius: 10px; padding: .6rem 1rem; }
    .st-key-login [data-testid="stFormSubmitButton"] button:hover { filter: brightness(1.05); transform: translateY(-1px); background: #eab308; color: #14120f; }
    .demo-box { margin-top: 1rem; background: rgba(245, 158, 11, 0.08); border: 1px dashed rgba(245, 158, 11, 0.4); border-radius: 12px; padding: .7rem .9rem; }
    .demo-box b { color: #eab308; font-size: .7rem; letter-spacing: .12em; }
    .demo-box p { margin: .35rem 0 0; color: #F5F2EB; font-size: .9rem; line-height: 1.7; }
    .demo-box code { background: rgba(0,0,0,.3); color: #FDE68A; padding: .05rem .4rem; border-radius: .3rem; }
    .st-key-demo_login button { margin-top: .6rem; background: transparent; color: #FDE68A; border: 1px solid rgba(245, 158, 11, 0.5); border-radius: 10px; }
    .st-key-demo_login button:hover { background: rgba(245, 158, 11, 0.15); color: #FDE68A; transform: none; }
    .st-key-google_login button { background: #F5F2EB; color: #1f1b16; font-weight: 700; border: none; border-radius: 10px; padding: .6rem 1rem; }
    .st-key-google_login button:hover { background: #fff; color: #1f1b16; transform: translateY(-1px); }
    .or-line { display: flex; align-items: center; gap: .7rem; color: #8F8677; font-size: .75rem; margin: .9rem 0 .3rem; }
    .or-line::before, .or-line::after { content: ""; flex: 1; height: 1px; background: rgba(245, 158, 11, 0.18); }
    .login-title { font-family: Fraunces, serif; font-size: 1.5rem; font-weight: 700; color: #FCD34D; margin: 0 0 .2rem; }
    .login-sub { color: #A89F90; font-size: .88rem; margin: 0 0 1rem; }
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
if "user" not in st.session_state:
    st.session_state.user = None
if "scope" not in st.session_state:
    st.session_state.scope = None
if "video_title" not in st.session_state:
    st.session_state.video_title = None
if "index_status" not in st.session_state:
    st.session_state.index_status = None
if "indexed_at" not in st.session_state:
    st.session_state.indexed_at = {}
if "show_manual" not in st.session_state:
    st.session_state.show_manual = False


@st.cache_data(ttl=3600, show_spinner=False)
def video_info(video_id: str) -> dict:
    return fetch_video_info(video_id)


def activate_video(vid: str) -> None:
    st.session_state.video_id = vid
    st.session_state.video_title = video_info(vid).get("title")
    st.session_state.messages = []
    st.session_state.show_manual = False


def google_identity() -> str | None:
    """Email of the visitor signed in with Google, or None (also None when Google sign-in is not set up)."""
    try:
        if getattr(st.user, "is_logged_in", False):
            return (st.user.get("email") or "").strip().lower() or None
    except Exception:
        pass
    return None


def sign_out() -> None:
    was_google = google_identity() is not None
    st.session_state.clear()
    if was_google:
        st.logout()  # also forget the Google session cookie, otherwise the next run would sign in again


def clear_url() -> None:
    st.session_state.yt_url = ""


def index_video(url: str, pasted: str | None = None) -> None:
    """Fetch (or parse) the transcript, index it, and report the result in the sidebar."""
    started = time.time()
    bar = st.progress(0.05, text="Getting the transcript...")

    def on_progress(done: int, total: int) -> None:
        bar.progress(0.1 + 0.7 * done / total, text=f"Transcribing the video: {done}/{total} parts done")

    with st.spinner("Working..."):
        try:
            vid = extract_video_id(url)
            if pasted is None and video_is_indexed(vid, USER):  # already in the library: skip the slow steps
                activate_video(vid)
                bar.empty()
                st.session_state.index_status = {"vid": vid, "text": "was already indexed, so it is ready to use."}
                return
            chunks, method = load_transcript_chunks(url, pasted_transcript=pasted, progress=on_progress)
            bar.progress(0.85, text="Creating embeddings...")
            count = index_chunks(chunks, USER)
            bar.empty()
            activate_video(vid)
            st.session_state.indexed_at[vid] = time.time()
            st.session_state.index_status = {
                "vid": vid,
                "text": f"Indexed {count} chunks for video ID {{vid}} using {method} in {time.time() - started:.0f}s.",
            }
        except Exception as exc:
            bar.empty()
            st.session_state.index_status = None
            st.session_state.show_manual = True
            st.error(f"Indexing failed: {exc}")
            st.info("You can also paste the transcript yourself in the box below.")


def player_html(video_id: str, duration: str) -> str:
    pill = f'<div class="dur">{duration}</div>' if duration else ""
    return f"""
    <style>
      html, body {{ margin: 0; background: #1E1A16; }}
      .w {{ position: relative; width: 100%; height: 100vh; overflow: hidden; cursor: pointer; background: #14100D; }}
      .w img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
      .play {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; }}
      .play span {{ width: 50px; height: 50px; border-radius: 50%; background: rgba(20, 18, 15, .62); border: 1px solid rgba(255, 255, 255, .35);
        display: flex; align-items: center; justify-content: center; transition: transform .15s, background .15s; }}
      .w:hover .play span {{ transform: scale(1.08); background: rgba(234, 179, 8, .9); }}
      .dur {{ position: absolute; right: 8px; bottom: 8px; background: rgba(0, 0, 0, .78); color: #fff; font: 600 11px Inter, sans-serif;
        padding: 2px 6px; border-radius: 6px; }}
    </style>
    <div class="w" id="w">
      <img src="https://img.youtube.com/vi/{video_id}/hqdefault.jpg" alt="" onerror="this.style.display='none'">
      <div class="play"><span><svg width="18" height="18" viewBox="0 0 24 24" fill="#fff"><path d="M8 5v14l11-7z"/></svg></span></div>
      {pill}
    </div>
    <script>
      document.getElementById('w').onclick = function () {{
        this.innerHTML = '<iframe src="https://www.youtube.com/embed/{video_id}?autoplay=1&rel=0" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen style="width:100%;height:100%;border:0"></iframe>';
      }};
    </script>
    """


GOOGLE_ENABLED = os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".streamlit", "secrets.toml"))
_allowed = {e.strip().lower() for e in os.getenv("ALLOWED_EMAILS", "").replace(";", ",").split(",") if e.strip()}
if not st.session_state.user and GOOGLE_ENABLED and google_identity():
    _email = google_identity()
    if _allowed and _email not in _allowed:
        st.error(f"{_email} is not on the allowed list for this app.")
        st.button("Use a different account", on_click=st.logout)
        st.stop()
    st.session_state.user = _email
    st.session_state.scope = _email

if not st.session_state.user:
    _demo = load_demo()
    _users = load_users()
    if _demo:
        _users.setdefault(_demo[0], _demo[1])

    def _sign_in(user: str) -> None:
        st.session_state.user = user
        # Everyone shares the public demo ID, so give each browser session its own private library.
        st.session_state.scope = f"{user}-{uuid.uuid4().hex[:8]}" if _demo and user == _demo[0] else user

    st.markdown(
        '<style>[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }</style>',
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid:
        with st.container(key="login"):
            st.markdown('<p class="login-title">Sign in</p><p class="login-sub">Sign in with Google, with your ID, or try the demo.</p>', unsafe_allow_html=True)
            if GOOGLE_ENABLED:
                st.button("Continue with Google", key="google_login", icon=":material/account_circle:", on_click=st.login, args=("google",), width="stretch")
                st.markdown('<p class="or-line"><span>or</span></p>', unsafe_allow_html=True)
            if not _users:
                st.error("Login is not set up yet. The owner needs to add an APP_USERS setting (see the README).")
            else:
                with st.form("login_form"):
                    _uid = st.text_input("User ID", autocomplete="username")
                    _pw = st.text_input("Password", type="password", autocomplete="current-password")
                    _go = st.form_submit_button("Sign in", width="stretch")
                if _go:
                    _ok, _msg = check_login(_users, _uid, _pw, no_lockout=_demo[0] if _demo else None)
                    if _ok:
                        _sign_in(_ok)
                        st.rerun()
                    else:
                        st.error(_msg)
                if _demo:
                    st.markdown(
                        '<div class="demo-box"><b>TRY THE DEMO</b>'
                        f'<p>User ID: <code>{html.escape(_demo[0])}</code><br>Password: <code>{html.escape(_demo[1])}</code></p></div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("Sign in as demo", key="demo_login", icon=":material/play_arrow:", width="stretch"):
                        _sign_in(_demo[0])
                        st.rerun()
    st.stop()

USER = st.session_state.scope or st.session_state.user  # private data scope (per session for the demo ID)

with st.sidebar:
    st.header("Import a Video")
    st.markdown('<p class="side-sub">Add a lecture to your library.</p>', unsafe_allow_html=True)
    with st.container(key="urlbox"):
        yt_url = st.text_input(
            ":material/smart_display: YouTube URL", key="yt_url", placeholder="https://www.youtube.com/watch?v=..."
        )
        if st.session_state.get("yt_url"):
            st.button("", key="clear_url", icon=":material/close:", on_click=clear_url, help="Clear")
    with st.container(key="fetch"):
        fetch_clicked = st.button("Fetch & Index Transcript", icon=":material/auto_awesome:", width="stretch")
    if fetch_clicked:
        if not yt_url.strip():
            st.warning("Paste a YouTube URL first.")
        else:
            index_video(yt_url.strip())

    status = st.session_state.index_status
    if status:
        st.markdown(
            '<div class="status-card"><span class="pill">&#10003; READY</span>'
            f'<p>{html.escape(status["text"]).replace("{vid}", "<code>" + html.escape(status["vid"]) + "</code>") if "{vid}" in status["text"] else "Video <code>" + html.escape(status["vid"]) + "</code> " + html.escape(status["text"])}</p></div>',
            unsafe_allow_html=True,
        )

    library = library_videos(USER)
    lib_by_id = {v["video_id"]: v for v in library}

    if st.session_state.video_id:
        _vid = st.session_state.video_id
        info = video_info(_vid)
        stats = lib_by_id.get(_vid, {})
        meta = [m for m in (
            info.get("author"),
            time_ago(st.session_state.indexed_at.get(_vid), time.time()),
        ) if m]
        with st.container(key="vidcard"):
            _player = player_html(_vid, format_duration(stats.get("duration")))
            if hasattr(st, "iframe"):  # newer Streamlit: components.html is being removed
                st.iframe(_player, height=170)
            else:
                components.html(_player, height=170)
            st.markdown(
                '<div class="vid-meta">'
                f'<p class="vid-title">{html.escape(st.session_state.video_title or info.get("title") or "Active lecture")}</p>'
                f'<p class="vid-sub">{html.escape(" • ".join(meta))}</p></div>',
                unsafe_allow_html=True,
            )

    st.markdown(f'<div class="side-label">LIBRARY <b>({len(library)})</b></div>', unsafe_allow_html=True)
    with st.container(key="library"):
        if not library:
            st.caption("Indexed lectures will show up here.")
        for v in library:
            title = (video_info(v["video_id"]).get("title") if v["video_id"] == st.session_state.video_id else None) or v["video_id"]
            marker = "\u25B6 " if v["video_id"] == st.session_state.video_id else ""
            st.button(
                f'{marker}{title}  \u00B7  {format_duration(v["duration"])}',
                key=f"lib_{v['video_id']}",
                on_click=activate_video,
                args=(v["video_id"],),
                width="stretch",
            )

    with st.expander("Or paste the transcript yourself", expanded=st.session_state.show_manual):
        st.caption(
            "On YouTube, open the video, click ...more, then Show transcript, and copy it "
            "with its times (for example 0:03 Welcome...). The URL above is still needed."
        )
        pasted_text = st.text_area("Transcript", height=160, label_visibility="collapsed")
        if st.button("Index pasted transcript", width="stretch"):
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
    st.divider()
    st.markdown(f'<p class="vid-sub">Signed in as <b style="color:#FDE68A">{html.escape(st.session_state.user)}</b></p>', unsafe_allow_html=True)
    st.button("Sign out", key="signout", icon=":material/logout:", on_click=sign_out, width="stretch")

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
                result = answer_question(question=prompt, video_id=target_vid, top_k=4, user_id=USER)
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
