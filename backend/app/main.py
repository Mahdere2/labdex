from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from app.api.routes import router
from app.config import settings
from app.core.export import export_after_scan
from app.core.scan import run_scan
from app.core.schedule import Schedule
from app.db import get_engine, init_db

log = logging.getLogger("labdex")


def scheduled_scan() -> None:
    with Session(get_engine()) as session:
        scan = run_scan(session, settings.load_sources())
        log.info("Scan %s finished: %s", scan.id, scan.status)
        export_after_scan(session, settings.load_export)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    schedule = Schedule(scheduled_scan, settings.scan_interval_hours)
    app.state.schedule = schedule
    with Session(get_engine()) as session:
        schedule.start(session)
    if settings.demo:
        scheduled_scan()
    yield
    schedule.stop()


app = FastAPI(title="Labdex", version="0.1.0", lifespan=lifespan)
app.include_router(router)

static_dir = settings.static_dir or Path(__file__).resolve().parents[2] / "frontend" / "build"
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="ui")
