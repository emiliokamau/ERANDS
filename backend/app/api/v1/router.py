"""Versioned API v1 router."""

from fastapi import APIRouter

from app.modules.profiles.router import router as profiles_router

v1_router = APIRouter()
v1_router.include_router(profiles_router, prefix="/profiles", tags=["profiles"])
