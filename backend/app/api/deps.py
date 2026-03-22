from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User, UserRole

bearer = HTTPBearer()

async def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    uid = decode_access_token(creds.credentials)
    if not uid:
        raise HTTPException(401, "Invalid token", headers={"WWW-Authenticate": "Bearer"})
    user = (await db.execute(select(User).where(User.id == uid, User.is_active == True))).scalar_one_or_none()
    if not user:
        raise HTTPException(401, "User not found")
    return user

async def get_current_active_user(u: User = Depends(get_current_user)) -> User:
    return u

async def require_admin(u: User = Depends(get_current_user)) -> User:
    if u.role != UserRole.ADMIN:
        raise HTTPException(403, "Admin required")
    return u

async def require_admin_or_agent(u: User = Depends(get_current_user)) -> User:
    if u.role not in (UserRole.ADMIN, UserRole.AGENT):
        raise HTTPException(403, "Agent/Admin required")
    return u
