"""Aggregated API router mounted at /api."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    analytics,
    customers,
    dashboard,
    data_upload,
    health,
    model,
    quality,
    recommendations,
    reports,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(dashboard.router)
api_router.include_router(customers.router)
api_router.include_router(data_upload.router)
api_router.include_router(analytics.router)
api_router.include_router(model.router)
api_router.include_router(recommendations.router)
api_router.include_router(reports.router)
api_router.include_router(quality.router)
