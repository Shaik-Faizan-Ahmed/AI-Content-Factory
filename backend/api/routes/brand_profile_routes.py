import json
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from api.dependencies import get_current_user
from config.database import get_db
from models.db_models import BrandProfile, User

router = APIRouter(prefix="/brand-profile", tags=["brand-profile"])


class BrandProfileRequest(BaseModel):
    profile: dict


@router.get("")
def get_brand_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(BrandProfile).filter(BrandProfile.user_id == current_user.id).first()
    try:
        profile = json.loads(row.profile_json) if row else {}
    except (TypeError, ValueError):
        profile = {}
    return {"profile": profile}


@router.put("")
def save_brand_profile(request: BrandProfileRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Keep profile payload bounded; images are limited by the frontend to 2 MB.
    encoded = json.dumps(request.profile, ensure_ascii=False)
    if len(encoded) > 3_000_000:
        from fastapi import HTTPException
        raise HTTPException(status_code=413, detail="Brand profile is too large. Use a smaller logo image.")
    row = db.query(BrandProfile).filter(BrandProfile.user_id == current_user.id).first()
    if row:
        row.profile_json = encoded
    else:
        row = BrandProfile(user_id=current_user.id, profile_json=encoded)
        db.add(row)
    db.commit()
    return {"profile": request.profile}
