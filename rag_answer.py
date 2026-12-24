import os
from dotenv import load_dotenv
from google import genai
from index_store import search_chunks

load_dotenv()

CHAT_MODEL = "gemini-3.5-flash-lite"


def get_genai_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found in .env")
    return genai.Client(api_key=api_key)


def answer_question(question: str, video_id: str | None = None, top_k: int = 4, user_id: str | None = None) -> dict:
    matches = search_chunks(query=question, video_id=video_id, top_k=top_k, user_id=user_id)

    if not matches:
        return {
            "answer": "I could not find relevant transcript segments for that question.",
            "sources": [],
        }

    context_blocks = []
    for idx, m in enumerate(matches, start=1):
        context_blocks.append(
            f"[Source {idx} | Timestamp: {m['timestamp']} | URL: {m['url']}]\n{m['text']}"
        )
    context_text = "\n\n---\n\n".join(context_blocks)

    prompt = f"""You are a helpful YouTube Lecture Assistant.
Answer the user's question using ONLY the provided transcript excerpts below.
- If the excerpts do not contain enough information to answer, say so clearly rather than guessing.
- Reference exact timestamps like [MM:SS] when citing points from the lecture.
- Keep your answer clear, structured, and concise.

Transcript Excerpts:
{context_text}

Question:
{question}
"""

    client = get_genai_client()
    response = client.models.generate_content(
        model=CHAT_MODEL,
        contents=prompt,
    )

    return {
        "answer": response.text.strip(),
        "sources": matches,
    }


if __name__ == "__main__":
    vid = input("Optional video_id filter (press Enter to search all): ").strip() or None
    q = input("Ask a question about the indexed lecture: ").strip()

    result = answer_question(question=q, video_id=vid, top_k=4)
    print("\n--- Answer ---\n")
    print(result["answer"])

    print("\n--- Sources ---")
    for s in result["sources"]:
        print(f"[{s['timestamp']}] {s['url']}")
