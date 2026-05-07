from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlmodel import Session, select
from datetime import datetime, timedelta
from app.core.db import get_session
from app.core.security import hash_password, verify_password, create_token, random_code
from app.models.user import User
from app.models.token import VerificationToken, RevokedToken
from app.workers.queue import enqueue_email
from app.core.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])

class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, examples=["Damirzhan Bakbergen"])
    email: EmailStr = Field(examples=["admin@test.com"])
    password: str = Field(min_length=6, examples=["Admin123!"])
    role: str = Field(default="staff", examples=["admin"])

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class RefreshIn(BaseModel):
    refresh_token: str

class EmailIn(BaseModel):
    email: EmailStr

class ResetPasswordIn(BaseModel):
    token: str
    new_password: str = Field(min_length=6)

@router.post("/register")
def register(data: RegisterIn, session: Session = Depends(get_session)):
    existing = session.exec(select(User).where(User.email == data.email)).first()
    if existing:
        raise HTTPException(409, "Email already registered")
    if data.role not in ["admin", "manager", "staff"]:
        raise HTTPException(422, "Role must be admin, manager, or staff")
    user = User(full_name=data.full_name, email=data.email, hashed_password=hash_password(data.password), role=data.role)
    session.add(user)
    session.commit()
    session.refresh(user)
    token = random_code()
    vt = VerificationToken(user_id=user.id, token=token, purpose="verify_email", expires_at=datetime.utcnow()+timedelta(hours=24))
    session.add(vt)
    session.commit()
    verify_link = f"http://127.0.0.1:8000/auth/verify-email?token={token}"
    enqueue_email(user.email, "Verify your LeanStock account", f"Click this link to verify your account:\n{verify_link}")
    return {"message": "User registered. Check email/console for verification link.", "user_id": user.id, "dev_verify_token": token if settings.ENV == "dev" else None}

@router.get("/verify-email")
def verify_email(token: str, session: Session = Depends(get_session)):
    vt = session.exec(select(VerificationToken).where(VerificationToken.token == token, VerificationToken.purpose == "verify_email")).first()
    if not vt or vt.used or vt.expires_at < datetime.utcnow():
        raise HTTPException(400, "Invalid or expired token")
    user = session.get(User, vt.user_id)
    user.is_verified = True
    vt.used = True
    session.add(user); session.add(vt); session.commit()
    return {"message": "Email verified successfully"}

@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == data.email)).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(401, "Invalid credentials")
    if not user.is_verified:
        raise HTTPException(403, "Verify email before login")
    return TokenOut(
        access_token=create_token(str(user.id), user.role, "access"),
        refresh_token=create_token(str(user.id), user.role, "refresh", days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )

@router.post("/refresh", response_model=TokenOut)
def refresh(data: RefreshIn):
    from app.core.security import decode_token
    try:
        payload = decode_token(data.refresh_token)
    except ValueError:
        raise HTTPException(401, "Invalid refresh token")
    if payload.get("type") != "refresh":
        raise HTTPException(401, "Refresh token required")
    return TokenOut(
        access_token=create_token(payload["sub"], payload["role"], "access"),
        refresh_token=create_token(payload["sub"], payload["role"], "refresh", days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )

@router.post("/logout")
def logout(data: RefreshIn, session: Session = Depends(get_session)):
    session.add(RevokedToken(token=data.refresh_token)); session.commit()
    return {"message": "Logged out"}

@router.post("/forgot-password")
def forgot_password(data: EmailIn, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == data.email)).first()
    if user:
        token = random_code()
        session.add(VerificationToken(user_id=user.id, token=token, purpose="reset_password", expires_at=datetime.utcnow()+timedelta(hours=1)))
        session.commit()
        enqueue_email(user.email, "LeanStock password reset", f"Use this reset token: {token}")
    return {"message": "If email exists, reset instructions were sent."}

@router.post("/reset-password")
def reset_password(data: ResetPasswordIn, session: Session = Depends(get_session)):
    vt = session.exec(select(VerificationToken).where(VerificationToken.token == data.token, VerificationToken.purpose == "reset_password")).first()
    if not vt or vt.used or vt.expires_at < datetime.utcnow():
        raise HTTPException(400, "Invalid or expired token")
    user = session.get(User, vt.user_id)
    user.hashed_password = hash_password(data.new_password)
    vt.used = True
    session.add(user); session.add(vt); session.commit()
    return {"message": "Password changed"}
