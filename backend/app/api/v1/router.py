from fastapi import APIRouter
from app.api.v1.endpoints import auth, users, properties, ai, dashboard

api_router = APIRouter()
api_router.include_router(auth.router,       prefix="/auth",       tags=["Auth"])
api_router.include_router(users.router,      prefix="/users",      tags=["Users"])
api_router.include_router(properties.router, prefix="/properties", tags=["Properties"])
api_router.include_router(ai.router,         prefix="/ai",         tags=["AI & ML"])
api_router.include_router(dashboard.router,  prefix="/dashboard",  tags=["Dashboard"])
