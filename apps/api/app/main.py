from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import errors
from app.api import routes_demo, routes_documents, routes_health, routes_misc
from app.config import get_settings
from app.db.session import init_db
from app.deps import get_factory, get_runner
from app.workflow.runner import fail_orphaned_jobs


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    factory = app.dependency_overrides.get(get_factory, get_factory)()  # tests swap these dependencies
    init_db(factory.kw["bind"])  # dev convenience; production schema comes from Alembic migrations
    with factory() as s:
        fail_orphaned_jobs(s)  # a restart leaves no worker for jobs that were running
    yield
    app.dependency_overrides.get(get_runner, get_runner)().shutdown()


def create_app() -> FastAPI:
    app = FastAPI(title="VERIX API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins.split(","),
        allow_methods=["*"],
        allow_headers=["*"],
    )
    errors.install(app)
    app.include_router(routes_health.router, prefix="/api/v1")
    app.include_router(routes_documents.router, prefix="/api/v1")
    app.include_router(routes_misc.router, prefix="/api/v1")
    app.include_router(routes_demo.router, prefix="/api/v1")
    return app


app = create_app()
