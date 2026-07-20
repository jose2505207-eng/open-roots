"""Slice B HTTP surface: the `/api/v1` routers built on top of the Slice A
service layer. `build_api_router()` is mounted under `/api/v1` in
`openroots_api.main.create_app`."""

from __future__ import annotations

from fastapi import APIRouter

from openroots_api.api import events, module_events, observations, proposals, timeline, work_orders


def build_api_router() -> APIRouter:
    router = APIRouter()
    router.include_router(observations.router)
    router.include_router(proposals.router)
    router.include_router(work_orders.router)
    router.include_router(timeline.router)
    router.include_router(events.router)
    router.include_router(module_events.router)
    return router


__all__ = ["build_api_router"]
