from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from config.database import get_db
from api.dependencies import get_current_user
from models.db_models import User, PlatformConnection
from services.wordpress_service import WordPressService

router = APIRouter(prefix="/auth/wordpress", tags=["wordpress"])


class WordPressConnectRequest(BaseModel):
    site_url:     str
    username:     str
    app_password: str


@router.post("/connect")
def wordpress_connect(
    request: WordPressConnectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Test credentials and save them if valid."""
    try:
        info = WordPressService.test_connection(
            site_url=request.site_url,
            username=request.username,
            app_password=request.app_password,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    existing = db.query(PlatformConnection).filter(
        PlatformConnection.user_id == current_user.id,
        PlatformConnection.platform == "wordpress",
    ).first()

    if existing:
        existing.access_token  = request.app_password
        existing.refresh_token = request.username
        existing.channel_name  = info["display_name"]
        existing.channel_id    = info["site_url"]
    else:
        conn = PlatformConnection(
            user_id       = current_user.id,
            platform      = "wordpress",
            access_token  = request.app_password,
            refresh_token = request.username,
            channel_name  = info["display_name"],
            channel_id    = info["site_url"],
        )
        db.add(conn)

    db.commit()

    return {
        "connected":    True,
        "display_name": info["display_name"],
        "site_url":     info["site_url"],
    }


@router.get("/status")
def wordpress_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conn = db.query(PlatformConnection).filter(
        PlatformConnection.user_id == current_user.id,
        PlatformConnection.platform == "wordpress",
    ).first()

    if not conn:
        return {"connected": False}

    return {
        "connected":    True,
        "display_name": conn.channel_name or "",
        "site_url":     conn.channel_id or "",
    }


@router.delete("/disconnect")
def wordpress_disconnect(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conn = db.query(PlatformConnection).filter(
        PlatformConnection.user_id == current_user.id,
        PlatformConnection.platform == "wordpress",
    ).first()

    if conn:
        db.delete(conn)
        db.commit()

    return {"status": "disconnected"}
