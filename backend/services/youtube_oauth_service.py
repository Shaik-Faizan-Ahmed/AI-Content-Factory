import os
import requests
from pathlib import Path
from dotenv import load_dotenv
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

CLIENT_ID     = os.getenv("GOOGLE_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
REDIRECT_URI  = os.getenv("GOOGLE_REDIRECT_URI")

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
]

AUTH_URL  = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"


class YouTubeOAuthService:

    @staticmethod
    def get_auth_url(user_id: str) -> str:
        params = {
            "client_id":     CLIENT_ID,
            "redirect_uri":  REDIRECT_URI,
            "response_type": "code",
            "scope":         " ".join(SCOPES),
            "access_type":   "offline",
            "prompt":        "consent",
            "state":         user_id,
        }
        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{AUTH_URL}?{query}"

    @staticmethod
    def exchange_code(code: str) -> dict:
        resp = requests.post(TOKEN_URL, data={
            "code":          code,
            "client_id":     CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uri":  REDIRECT_URI,
            "grant_type":    "authorization_code",
        })
        if not resp.ok:
            raise Exception(resp.json())
        data = resp.json()
        from datetime import datetime, timedelta
        expires_at = datetime.utcnow() + timedelta(seconds=data.get("expires_in", 3600))
        return {
            "access_token":  data["access_token"],
            "refresh_token": data.get("refresh_token", ""),
            "expires_at":    expires_at,
        }

    @staticmethod
    def get_channel_info(access_token: str, refresh_token: str) -> dict:
        creds = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET,
            token_uri=TOKEN_URL,
        )
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        yt = build("youtube", "v3", credentials=creds)
        resp = yt.channels().list(part="snippet", mine=True).execute()
        items = resp.get("items", [])
        if not items:
            return {"channel_name": "", "channel_id": ""}
        return {
            "channel_name": items[0]["snippet"].get("title", ""),
            "channel_id":   items[0]["id"],
        }

    @staticmethod
    def refresh_credentials(access_token: str, refresh_token: str) -> Credentials:
        creds = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET,
            token_uri=TOKEN_URL,
        )
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        return creds
