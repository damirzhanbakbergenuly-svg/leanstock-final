from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select
from app.core.db import get_session
from app.routes.deps import require_roles
from app.models.user import User
from app.models.inventory import AuditLog

router = APIRouter(prefix="/admin", tags=["Admin"])

class RoleUpdate(BaseModel):
    role: str

@router.get("/users")
def list_users(offset: int = 0, limit: int = 20, session: Session = Depends(get_session), admin: User = Depends(require_roles("admin"))):
    return session.exec(select(User).offset(offset).limit(limit)).all()

@router.patch("/users/{user_id}/role")
def change_role(user_id: int, data: RoleUpdate, session: Session = Depends(get_session), admin: User = Depends(require_roles("admin"))):
    if data.role not in ["admin", "manager", "staff"]:
        raise HTTPException(422, "Role must be admin, manager, or staff")
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
    user.role = data.role
    session.add(user); session.add(AuditLog(actor_id=admin.id, action="change_role", entity="user", entity_id=user.id, details=data.role)); session.commit()
    return {"message": "Role updated", "user_id": user.id, "role": user.role}

@router.get("/audit-logs")
def audit_logs(offset: int = 0, limit: int = 50, session: Session = Depends(get_session), admin: User = Depends(require_roles("admin"))):
    return session.exec(select(AuditLog).order_by(AuditLog.id.desc()).offset(offset).limit(limit)).all()
