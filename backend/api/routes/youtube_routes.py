from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from datetime import datetime

from config.database import get_db
from api.dependencies import get_current_user
from models.db_models import User, PlatformConnection
from services.youtube_oauth_service import YouTubeOAuthService

router = APIRouter(prefix="/auth/youtube", tags=["youtube"])


@router.get("/connect")
def youtube_connect(current_user: User = Depends(get_current_user)):
    url = YouTubeOAuthService.get_auth_url(user_id=current_user.id)
    return {"url": url}


@router.get("/callback")
def youtube_callback(code: str, state: str, db: Session = Depends(get_db)):
    try:
        tokens = YouTubeOAuthService.exchange_code(code)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"OAuth exchange failed: {e}")

    channel = YouTubeOAuthService.get_channel_info(
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
    )

    existing = db.query(PlatformConnection).filter(
        PlatformConnection.user_id == state,
        PlatformConnection.platform == "youtube",
    ).first()

    if existing:
        existing.access_token  = tokens["access_token"]
        existing.refresh_token = tokens["refresh_token"]
        existing.expires_at    = tokens["expires_at"]
        existing.channel_name  = channel["channel_name"]
        existing.channel_id    = channel["channel_id"]
    else:
        conn = PlatformConnection(
            user_id       = state,
            platform      = "youtube",
            access_token  = tokens["access_token"],
            refresh_token = tokens["refresh_token"],
            expires_at    = tokens["expires_at"],
            channel_name  = channel["channel_name"],
            channel_id    = channel["channel_id"],
        )
        db.add(conn)

    db.commit()
    return RedirectResponse(url="http://localhost:5173/settings?youtube=connected")


@router.get("/status")
def youtube_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conn = db.query(PlatformConnection).filter(
        PlatformConnection.user_id == current_user.id,
        PlatformConnection.platform == "youtube",
    ).first()
    if not conn:
        return {"connected": False}
    return {
        "connected":    True,
        "channel_name": conn.channel_name or "",
        "channel_id":   conn.channel_id or "",
    }


@router.delete("/disconnect")
def youtube_disconnect(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conn = db.query(PlatformConnection).filter(
        PlatformConnection.user_id == current_user.id,
        PlatformConnection.platform == "youtube",
    ).first()
    if conn:
        db.delete(conn)
        db.commit()
    return {"status": "disconnected"}
