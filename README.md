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
