from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional

class VerificationToken(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    token: str = Field(index=True, unique=True)
    purpose: str = Field(index=True)  # verify_email, reset_password
    used: bool = False
    expires_at: datetime

class RevokedToken(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    token: str = Field(index=True, unique=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
