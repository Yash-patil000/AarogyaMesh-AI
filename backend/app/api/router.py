"""Versioned API v1 router aggregation."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import facilities, health, logs, requests, simulation

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health.router)
api_v1_router.include_router(facilities.router)
api_v1_router.include_router(requests.router)
api_v1_router.include_router(simulation.router)
api_v1_router.include_router(logs.router)
