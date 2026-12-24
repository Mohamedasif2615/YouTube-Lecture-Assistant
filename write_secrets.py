"""Build .streamlit/secrets.toml for "Sign in with Google" from environment variables.

Set these on the host (for example Render > Environment):
    GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET     from Google Cloud Console (required)
    AUTH_REDIRECT_URI                          optional, defaults to $RENDER_EXTERNAL_URL/oauth2callback
    AUTH_COOKIE_SECRET                         optional, a random one is made if missing
If the Google variables are missing nothing is written and the app simply hides the Google button.
"""
import json
import os
import secrets
from pathlib import Path


def build() -> str | None:
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        return None
    base = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
    redirect = os.getenv("AUTH_REDIRECT_URI", "").strip() or (f"{base}/oauth2callback" if base else "http://localhost:8501/oauth2callback")
    cookie = os.getenv("AUTH_COOKIE_SECRET", "").strip() or secrets.token_urlsafe(32)
    q = json.dumps  # TOML basic strings use the same escaping as JSON strings
    return (
        "[auth]\n"
        f"redirect_uri = {q(redirect)}\n"
        f"cookie_secret = {q(cookie)}\n\n"
        "[auth.google]\n"
        f"client_id = {q(client_id)}\n"
        f"client_secret = {q(client_secret)}\n"
        'server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"\n'
    )


if __name__ == "__main__":
    text = build()
    if text:
        target = Path(__file__).resolve().parent / ".streamlit" / "secrets.toml"
        target.parent.mkdir(exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print("Google sign-in configured.")
    else:
        print("Google sign-in not configured (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET not set).")
