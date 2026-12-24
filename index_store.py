import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import chromadb
from dotenv import load_dotenv
from google import genai

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
CHROMA_PATH = BASE_DIR / "chroma_db"
COLLECTION_NAME = "youtube_transcripts"
EMBED_MODEL = "gemini-embedding-001"


def get_genai_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found in .env")
    return genai.Client(api_key=api_key)


def get_collection():
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    return client.get_or_create_collection(name=COLLECTION_NAME)


EMBED_BATCH = 100  # the embedding API accepts up to 100 texts per request


def _embed_batch(client: genai.Client, texts: list[str]) -> list[list[float]]:
    response = client.models.embed_content(model=EMBED_MODEL, contents=texts)
    return [emb.values for emb in response.embeddings]


def embed_texts(client: genai.Client, texts: list[str]) -> list[list[float]]:
    batches = [texts[i:i + EMBED_BATCH] for i in range(0, len(texts), EMBED_BATCH)]
    if len(batches) <= 1:
        return _embed_batch(client, texts)
    with ThreadPoolExecutor(max_workers=min(4, len(batches))) as pool:
        return [vec for part in pool.map(lambda b: _embed_batch(client, b), batches) for vec in part]


def _where(user_id: str | None, video_id: str | None = None) -> dict | None:
    """Chroma filter that keeps each user's data separate (and optionally limits it to one video)."""
    conditions = []
    if user_id:
        conditions.append({"user_id": user_id})
    if video_id:
        conditions.append({"video_id": video_id})
    if not conditions:
        return None
    return conditions[0] if len(conditions) == 1 else {"$and": conditions}


def video_is_indexed(video_id: str, user_id: str | None = None) -> bool:
    """True if this video already has chunks in the store, so it does not need to be transcribed again."""
    try:
        return bool(get_collection().get(where=_where(user_id, video_id), limit=1)["ids"])
    except Exception:
        return False


def library_videos(user_id: str | None = None) -> list[dict]:
    """Every indexed video with its chunk count and approximate length (last chunk start + one window)."""
    try:
        metadatas = get_collection().get(where=_where(user_id), include=["metadatas"])["metadatas"] or []
    except Exception:
        return []
    stats: dict[str, dict] = {}
    for m in metadatas:
        d = stats.setdefault(m["video_id"], {"video_id": m["video_id"], "chunks": 0, "last": 0})
        d["chunks"] += 1
        d["last"] = max(d["last"], int(m.get("start_seconds", 0)))
    return [
        {"video_id": d["video_id"], "chunks": d["chunks"], "duration": d["last"] + 45}
        for d in sorted(stats.values(), key=lambda d: d["video_id"])
    ]


def index_chunks(chunks: list[dict], user_id: str | None = None) -> int:
    if not chunks:
        return 0

    client = get_genai_client()
    collection = get_collection()

    owner = user_id or "shared"
    ids = [f"{owner}_{c['video_id']}_{c['start_seconds']}_{i}" for i, c in enumerate(chunks)]
    documents = [c["text"] for c in chunks]
    metadatas = [
        {
            "video_id": c["video_id"],
            "start_seconds": c["start_seconds"],
            "timestamp": c["timestamp"],
            "url": c["url"],
            "user_id": owner,
        }
        for c in chunks
    ]

    embeddings = embed_texts(client, documents)

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return len(ids)


def search_chunks(query: str, video_id: str | None = None, top_k: int = 4, user_id: str | None = None) -> list[dict]:
    client = get_genai_client()
    collection = get_collection()

    query_embedding = embed_texts(client, [query])[0]
    where_filter = _where(user_id, video_id)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where_filter,
    )

    matches = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]

    for doc, meta in zip(docs, metas):
        matches.append({
            "text": doc,
            "video_id": meta["video_id"],
            "start_seconds": meta["start_seconds"],
            "timestamp": meta["timestamp"],
            "url": meta["url"],
        })
    return matches


if __name__ == "__main__":
    from ingest import fetch_and_chunk_transcript

    url = input("Paste a YouTube video URL: ").strip()
    chunks = fetch_and_chunk_transcript(url)
    count = index_chunks(chunks)
    print(f"Indexed {count} chunks into {CHROMA_PATH}.")

    q = input("Ask a test question about the video: ").strip()
    hits = search_chunks(q, video_id=chunks[0]["video_id"], top_k=3)
    for h in hits:
        print(f"\n[{h['timestamp']}] {h['url']}\n{h['text'][:220]}...")
