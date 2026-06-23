from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session
from config.database import get_db
from api.schemas.auth_schema import SignupRequest, LoginRequest, AuthResponse
from api.dependencies import get_current_user
from services.auth_service import (
    get_user_by_email,
    create_user,
    verify_password,
    create_access_token,
)
from models.db_models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=AuthResponse)
def signup(request: SignupRequest, db: Session = Depends(get_db)):
    existing = get_user_by_email(db, request.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )
    user = create_user(db, email=request.email, password=request.password, name=request.name)
    token = create_access_token(user.id)
    return AuthResponse(token=token, user_id=user.id, email=user.email, name=user.name or "")


@router.post("/login", response_model=AuthResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, request.email)
    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token(user.id)
    return AuthResponse(token=token, user_id=user.id, email=user.email, name=user.name or "")


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "user_id": current_user.id,
        "email": current_user.email,
        "name": current_user.name or "",
    }
