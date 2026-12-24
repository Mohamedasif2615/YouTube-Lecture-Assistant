---
title: YouTube Lecture Assistant
emoji: 🎓
colorFrom: yellow
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# YouTube Lecture Assistant

A local Retrieval-Augmented Generation (RAG) app built with Streamlit, youtube-transcript-api, ChromaDB, and Google Gemini (google-genai) to index YouTube lecture transcripts and answer questions with timestamped citations.

## Project Structure
- app.py — Streamlit user interface for indexing lectures and asking questions
- ingest.py — Fetches and chunks YouTube transcripts with timestamps
- index_store.py — Stores and queries embeddings in a local ChromaDB database
- rag_answer.py — Generates grounded answers and timestamped citations with Gemini

## Setup and Run
1. Install dependencies: pip install -r requirements.txt
2. Create a .env file with GEMINI_API_KEY=your_api_key_here
3. Start the app: python -m streamlit run app.py


## If YouTube blocks the transcript (common on Streamlit Cloud)
YouTube refuses caption requests from most cloud servers, so the app now works in this order:
1. Downloads the captions with youtube-transcript-api.
2. If that fails, Gemini watches the video and writes a timestamped transcript. This also works for videos without captions. It uses your `GEMINI_API_KEY`; change the model with `GEMINI_TRANSCRIBE_MODEL` (default `gemini-3.5-flash-lite`).
3. If both fail, paste the transcript from YouTube (Show transcript) into the sidebar box.

Optional: set `YT_PROXY_URL` (or `WEBSHARE_PROXY_USERNAME` and `WEBSHARE_PROXY_PASSWORD`) in your Streamlit secrets to send caption requests through a proxy.

## Deploy on Hugging Face Spaces (free, no Streamlit badge)
1. Create a Space at https://huggingface.co/new-space, choose the **Docker** SDK (Blank template) and the free CPU hardware.
2. Upload this repository's files to the Space (or push to it with git).
3. In the Space, open **Settings > Variables and secrets** and add a secret named `GEMINI_API_KEY`.
4. The Space builds from the `Dockerfile` and serves the app at `https://<username>-<space-name>.hf.space`.

## Login
The app asks for a user ID and password before anything else. Accounts are set by the owner with the `APP_USERS` setting, as `userid:password` pairs separated by commas:

    APP_USERS=asif:MyPassword1,guest:AnotherPass2

- **Render:** open your service, go to Environment, add `APP_USERS`, then save. Render restarts the app.
- **Locally:** add the line to a `.env` file.
- If `APP_USERS` is empty the app stays locked and shows a notice instead of opening to everyone.
- Each user has a separate library: other users' videos and answers are never searched.
- Five wrong passwords for an ID lock that ID for five minutes.

### Public demo account
The login page also shows a demo account (`demo` / `demo1234`) with a one-click "Sign in as demo" button, so visitors can try the app without asking for an account.
- Every demo visitor gets a private library for their browser session, so strangers never see each other's lectures.
- The demo ID can never be locked out by wrong passwords.
- Change it with `DEMO_LOGIN=id:password`, or remove it with `DEMO_LOGIN=off` (environment setting on Render).

### Sign in with Google (optional)
Set these on the host (Render > Environment) and a "Continue with Google" button appears on the login page. Each Google email gets its own private library, and people stay signed in after a refresh.
- `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`: from Google Cloud Console > OAuth client (type: Web application).
- Authorized redirect URI in Google: `https://<your-app>.onrender.com/oauth2callback`.
- `ALLOWED_EMAILS` (optional): comma-separated emails. If set, only these Google accounts can enter.
- `AUTH_REDIRECT_URI` and `AUTH_COOKIE_SECRET` are optional. Render's own address is used by default.
