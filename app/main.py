"""FastAPI application exposing the SOP guide endpoint.

GET /api/sop/tasks/{id}/guide   guide text plus related assets, variables filled
GET /api/sop/tasks/{id}/usage   usage counters per template version and step
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.sop.clients.crm_client import CrmStub
from app.sop.clients.kb_client import KbClient
from app.sop.db import create_schema, make_engine, make_session_factory
from app.sop.guide.router import build_router


def create_app(engine=None, crm: CrmStub | None = None, kb: KbClient | None = None) -> FastAPI:
    """Build the app around a database engine and the two client stubs."""
    engine = engine or make_engine()
    session_factory = make_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_app):
        create_schema(engine)
        yield

    app = FastAPI(title="SOP Guide Renderer", version="1.0.0", lifespan=lifespan)
    app.include_router(build_router(session_factory, crm or CrmStub(), kb or KbClient()))

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()

