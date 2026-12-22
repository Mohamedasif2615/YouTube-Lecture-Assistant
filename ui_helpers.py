"""Small UI helpers for the Streamlit app (kept free of Streamlit imports so they are easy to test)."""
import json
import re
import urllib.parse
import urllib.request

TIMESTAMP_RE = re.compile(r"(?<!\\)\[(\d{1,2}:\d{2}(?::\d{2})?)\](?!\()")


def timestamp_to_seconds(ts: str) -> int:
    parts = [int(p) for p in ts.split(":")]
    seconds = 0
    for p in parts:
        seconds = seconds * 60 + p
    return seconds


def linkify_timestamps(text: str, sources: list[dict] | None, default_video_id: str | None) -> str:
    """Turn [MM:SS] / [H:MM:SS] citations into links that open the video at that time.

    The video is taken from a source with the same timestamp, else the active video,
    else the first source. Citations that are already links are left alone.
    """
    sources = sources or []
    by_ts = {s["timestamp"]: s["video_id"] for s in sources if s.get("timestamp") and s.get("video_id")}
    fallback = default_video_id or (sources[0]["video_id"] if sources else None)

    def repl(m: re.Match) -> str:
        ts = m.group(1)
        vid = by_ts.get(ts) or fallback
        if not vid:
            return m.group(0)
        return f"[\\[{ts}\\]](https://youtu.be/{vid}?t={timestamp_to_seconds(ts)})"

    return TIMESTAMP_RE.sub(repl, text)


def fetch_video_title(video_id: str, timeout: float = 4.0) -> str | None:
    """Best-effort title lookup through YouTube's public oEmbed endpoint. Returns None on any failure."""
    url = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(
        f"https://www.youtube.com/watch?v={video_id}", safe=""
    )
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return (json.load(resp).get("title") or "").strip() or None
    except Exception:
        return None
