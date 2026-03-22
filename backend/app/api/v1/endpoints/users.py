import structlog
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate
from app.api.deps import get_current_active_user, require_admin

router = APIRouter()
log    = structlog.get_logger()

@router.get("/", response_model=list[UserResponse], dependencies=[Depends(require_admin)])
async def list_users(skip: int=0, limit: int=50, db: AsyncSession=Depends(get_db)):
    rows = (await db.execute(select(User).offset(skip).limit(limit))).scalars().all()
    return rows

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: str, db: AsyncSession=Depends(get_db), cu: User=Depends(get_current_active_user)):
    if cu.id != user_id and cu.role != "admin":
        raise HTTPException(403, "Access denied")
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user: raise HTTPException(404, "Not found")
    return user

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(user_id: str, payload: UserUpdate, db: AsyncSession=Depends(get_db), cu: User=Depends(get_current_active_user)):
    if cu.id != user_id and cu.role != "admin":
        raise HTTPException(403, "Access denied")
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user: raise HTTPException(404, "Not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(user, k, v)
    await db.flush(); await db.refresh(user)
    return user
