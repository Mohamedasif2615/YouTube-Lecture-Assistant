import re
from youtube_transcript_api import YouTubeTranscriptApi


def extract_video_id(url_or_id: str) -> str:
    """Extract the 11-character YouTube video ID from a URL or raw ID."""
    pattern = r"(?:v=|\/|youtu\.be\/)([0-9A-Za-z_-]{11})"
    match = re.search(pattern, url_or_id)
    if match:
        return match.group(1)
    if len(url_or_id.strip()) == 11:
        return url_or_id.strip()
    raise ValueError("Could not extract a valid YouTube video ID.")


def format_timestamp(seconds: float) -> str:
    """Convert seconds into MM:SS or HH:MM:SS format."""
    total_sec = int(seconds)
    hrs, rem = divmod(total_sec, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hrs:02d}:{mins:02d}:{secs:02d}" if hrs else f"{mins:02d}:{secs:02d}"


def fetch_and_chunk_transcript(video_url: str, window_seconds: int = 45) -> list[dict]:
    """Fetch captions and merge short lines into ~45-second chunks."""
    video_id = extract_video_id(video_url)
    transcript = YouTubeTranscriptApi().fetch(video_id)

    chunks = []
    current_texts = []
    window_start = None

    for snippet in transcript:
        if window_start is None:
            window_start = snippet.start

        current_texts.append(snippet.text.strip())

        if (snippet.start + snippet.duration) - window_start >= window_seconds:
            start_sec = int(window_start)
            chunks.append({
                "video_id": video_id,
                "start_seconds": start_sec,
                "timestamp": format_timestamp(start_sec),
                "url": f"https://youtu.be/{video_id}?t={start_sec}",
                "text": " ".join(current_texts),
            })
            current_texts = []
            window_start = None

    if current_texts and window_start is not None:
        start_sec = int(window_start)
        chunks.append({
            "video_id": video_id,
            "start_seconds": start_sec,
            "timestamp": format_timestamp(start_sec),
            "url": f"https://youtu.be/{video_id}?t={start_sec}",
            "text": " ".join(current_texts),
        })

    return chunks


if __name__ == "__main__":
    test_url = input("Paste a YouTube video URL (with captions): ").strip()
    chunks = fetch_and_chunk_transcript(test_url)
    print(f"\nCreated {len(chunks)} chunks.\n")
    for c in chunks[:3]:
        print(f"[{c['timestamp']}] ({c['url']})")
        print(c["text"][:200] + "...\n")
