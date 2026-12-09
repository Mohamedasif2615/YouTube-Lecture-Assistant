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
