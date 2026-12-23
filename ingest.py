import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from dotenv import load_dotenv
from google import genai
from google.genai import types
from youtube_transcript_api import YouTubeTranscriptApi

load_dotenv()

# Model used to read the video directly when YouTube blocks caption downloads.
TRANSCRIBE_MODEL = os.getenv("GEMINI_TRANSCRIBE_MODEL", "gemini-3.5-flash-lite")

TRANSCRIBE_PROMPT = (
    "Transcribe the spoken audio of this video word for word, in the language it is spoken in. "
    "Write plain text only: one paragraph for every ~45 seconds of speech. "
    "Start each paragraph with its start time in square brackets, like [00:00], [00:45], [01:30], "
    "or [1:02:15] for videos longer than an hour. Do not add any other commentary, headings or summary."
)

# Matches "[MM:SS] text", "MM:SS text", "[H:MM:SS] text" and a bare "0:03" line.
TIMESTAMP_LINE = re.compile(r"^\s*\[?(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\]?[\s\-\u2013:]*(.*)$")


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


# --------------------------------------------------------------------------- #
# Transcript sources. Each returns a list of {"start": float, "end": float, "text": str}.
# --------------------------------------------------------------------------- #

def _caption_api() -> YouTubeTranscriptApi:
    """YouTube blocks most cloud servers. An optional proxy can be set with YT_PROXY_URL
    (for example http://user:pass@host:port) or Webshare credentials."""
    proxy_url = os.getenv("YT_PROXY_URL")
    ws_user, ws_pass = os.getenv("WEBSHARE_PROXY_USERNAME"), os.getenv("WEBSHARE_PROXY_PASSWORD")
    if proxy_url:
        from youtube_transcript_api.proxies import GenericProxyConfig

        return YouTubeTranscriptApi(proxy_config=GenericProxyConfig(http_url=proxy_url, https_url=proxy_url))
    if ws_user and ws_pass:
        from youtube_transcript_api.proxies import WebshareProxyConfig

        return YouTubeTranscriptApi(proxy_config=WebshareProxyConfig(proxy_username=ws_user, proxy_password=ws_pass))
    return YouTubeTranscriptApi()


def _segments_from_captions(video_id: str) -> list[dict]:
    transcript = _caption_api().fetch(video_id)
    return [
        {"start": s.start, "end": s.start + s.duration, "text": s.text.strip()}
        for s in transcript
        if s.text.strip()
    ]


def _timed_paragraphs_to_segments(text: str, window_seconds: int) -> list[dict]:
    """Turn '[MM:SS] text' paragraphs into segments. A segment ends where the next one starts."""
    entries: list[list] = []  # [start_seconds, [text parts]]
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = TIMESTAMP_LINE.match(line)
        if m:
            hrs, mins, secs, rest = m.groups()
            start = int(hrs or 0) * 3600 + int(mins) * 60 + int(secs)
            entries.append([start, [rest.strip()] if rest.strip() else []])
        elif entries:
            entries[-1][1].append(line)  # continuation of the previous paragraph

    segments = []
    for i, (start, parts) in enumerate(entries):
        body = " ".join(parts).strip()
        if not body:
            continue
        end = entries[i + 1][0] if i + 1 < len(entries) else start + window_seconds
        segments.append({"start": float(start), "end": float(max(end, start + 1)), "text": body})
    return segments


RETRY_DELAYS = (4, 10, 20, 30)  # seconds to wait between attempts when Gemini is busy
BUSY_MARKERS = ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "500", "INTERNAL", "overloaded", "high demand", "timed out")


def _call_with_retries(fn):
    """Run fn(); if Gemini is temporarily busy, wait and try again a few times."""
    for attempt, delay in enumerate((*RETRY_DELAYS, None)):
        try:
            return fn()
        except Exception as exc:
            busy = any(m.lower() in str(exc).lower() for m in BUSY_MARKERS)
            if delay is None or not busy:
                raise
            time.sleep(delay)


MAX_SLICES = 48      # up to 4 hours of video
SLICE_SECONDS = 300  # each Gemini call transcribes a 5-minute slice, and slices run in parallel
WAVE_SIZE = 12       # slices running at once (12 x 5 min = the first hour of video in one round)
FRAME_RATE = 0.25    # sample 1 frame every 4 s: lectures are about the audio, and fewer frames is faster


def _generate_fast(generate):
    """Call generate() with low video resolution; drop the setting if the model rejects it."""
    try:
        return _call_with_retries(lambda: generate(media_resolution=types.MediaResolution.MEDIA_RESOLUTION_LOW))
    except Exception as exc:
        if "resolution" not in str(exc).lower():
            raise
        return _call_with_retries(generate)


def _probe_duration(client, video_id: str) -> int | None:
    """Ask Gemini for the video length in seconds so every slice can start at once. None if unknown."""
    contents = types.Content(
        parts=[
            types.Part(
                file_data=types.FileData(file_uri=f"https://www.youtube.com/watch?v={video_id}"),
                video_metadata=types.VideoMetadata(fps=0.05),
            ),
            types.Part(text="Reply with only the total length of this video in whole seconds, as a single integer."),
        ]
    )

    def generate(**extra):
        return client.models.generate_content(
            model=TRANSCRIBE_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(temperature=0.0, max_output_tokens=20, **extra),
        )

    try:
        match = re.search(r"\d+", _generate_fast(generate).text or "")
        seconds = int(match.group()) if match else 0
        return seconds if 30 <= seconds <= MAX_SLICES * SLICE_SECONDS else None
    except Exception:
        return None


def _transcribe_slice(client, video_id: str, start: int, end: int) -> list[dict]:
    """Transcribe one slice of the video; returned times are absolute (from the video start)."""
    prompt = TRANSCRIBE_PROMPT + " If this part has no speech, reply with exactly: NO_SPEECH"
    contents = types.Content(
        parts=[
            types.Part(
                file_data=types.FileData(file_uri=f"https://www.youtube.com/watch?v={video_id}"),
                video_metadata=types.VideoMetadata(start_offset=f"{start}s", end_offset=f"{end}s", fps=FRAME_RATE),
            ),
            types.Part(text=prompt),
        ]
    )

    def generate(**extra):
        return client.models.generate_content(
            model=TRANSCRIBE_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(temperature=0.0, max_output_tokens=20000, **extra),
        )

    response = _generate_fast(generate)
    segments = _timed_paragraphs_to_segments(response.text or "", 45)
    # Gemini may label times from the slice start (0:00) or from the video start. Make them absolute.
    if segments and start and segments[0]["start"] < start / 2:
        for seg in segments:
            seg["start"] += start
            seg["end"] += start
    return segments


def _segments_from_gemini(video_id: str, window_seconds: int, progress=None) -> list[dict]:
    """Ask Gemini to watch the video. This runs on Google's servers, so YouTube does not block it.

    The video is cut into 10-minute slices that are transcribed in parallel, which is several
    times faster than one long transcript.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set.")
    client = genai.Client(api_key=api_key)

    results: dict[int, list[dict]] = {}
    errors: dict[int, Exception] = {}
    index = 0
    while index < MAX_SLICES:
        wave = list(range(index, min(index + WAVE_SIZE, MAX_SLICES)))
        done = 0
        with ThreadPoolExecutor(max_workers=len(wave)) as pool:
            futures = {
                pool.submit(_transcribe_slice, client, video_id, i * SLICE_SECONDS, (i + 1) * SLICE_SECONDS): i
                for i in wave
            }
            for fut in as_completed(futures):  # collected on the calling thread, so progress can update the UI
                i = futures[fut]
                try:
                    results[i] = fut.result()
                except Exception as exc:
                    errors[i] = exc
                done += 1
                if progress:
                    progress(done, len(wave))
        index += WAVE_SIZE
        if not results.get(wave[-1]):  # the last slice of the wave was empty or failed: the video ended
            break

    if 0 in errors:
        raise errors[0]
    ok = [i for i, segs in results.items() if segs]
    if not ok:
        raise RuntimeError("Gemini returned no timestamped transcript for this video.")
    # A failed slice before the last good one would leave a hole in the transcript.
    gaps = [i for i in errors if i < max(ok)]
    if gaps:
        raise errors[min(gaps)]
    segments = [seg for i in sorted(ok) for seg in results[i]]
    return segments


def parse_pasted_transcript(text: str, window_seconds: int = 45) -> list[dict]:
    """Parse a transcript copied from YouTube ('Show transcript') or any '[MM:SS] text' list."""
    segments = _timed_paragraphs_to_segments(text, window_seconds)
    if not segments:
        raise ValueError(
            "No timestamps found. Paste the transcript with its times, for example:\n0:03 Welcome to the lecture..."
        )
    return segments


# --------------------------------------------------------------------------- #
# Chunking
# --------------------------------------------------------------------------- #

def _chunk_segments(video_id: str, segments: list[dict], window_seconds: int) -> list[dict]:
    chunks = []
    current_texts: list[str] = []
    window_start = None
    last_end = 0.0

    def flush():
        start_sec = int(window_start)
        chunks.append({
            "video_id": video_id,
            "start_seconds": start_sec,
            "timestamp": format_timestamp(start_sec),
            "url": f"https://youtu.be/{video_id}?t={start_sec}",
            "text": " ".join(current_texts),
        })

    for seg in segments:
        if window_start is None:
            window_start = seg["start"]
        current_texts.append(seg["text"])
        last_end = seg["end"]
        if last_end - window_start >= window_seconds:
            flush()
            current_texts, window_start = [], None

    if current_texts and window_start is not None:
        flush()
    return chunks


def load_transcript_chunks(
    video_url: str, window_seconds: int = 45, pasted_transcript: str | None = None, progress=None
) -> tuple[list[dict], str]:
    """Return (chunks, method). Tries captions first, then Gemini, unless a transcript was pasted."""
    video_id = extract_video_id(video_url)

    if pasted_transcript and pasted_transcript.strip():
        segments = parse_pasted_transcript(pasted_transcript, window_seconds)
        return _chunk_segments(video_id, segments, window_seconds), "pasted transcript"

    try:
        segments = _segments_from_captions(video_id)
        return _chunk_segments(video_id, segments, window_seconds), "YouTube captions"
    except Exception as caption_error:
        try:
            segments = _segments_from_gemini(video_id, window_seconds, progress)
            return _chunk_segments(video_id, segments, window_seconds), "Gemini (captions were blocked)"
        except Exception as gemini_error:
            raise RuntimeError(
                "Could not get a transcript. "
                f"YouTube captions: {type(caption_error).__name__}. "
                f"Gemini fallback: {gemini_error}"
            ) from gemini_error


def fetch_and_chunk_transcript(video_url: str, window_seconds: int = 45) -> list[dict]:
    """Backward-compatible wrapper that returns only the chunks."""
    return load_transcript_chunks(video_url, window_seconds)[0]


if __name__ == "__main__":
    test_url = input("Paste a YouTube video URL: ").strip()
    chunks, method = load_transcript_chunks(test_url)
    print(f"\nCreated {len(chunks)} chunks using {method}.\n")
    for c in chunks[:3]:
        print(f"[{c['timestamp']}] ({c['url']})")
        print(c["text"][:200] + "...\n")
