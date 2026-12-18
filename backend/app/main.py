import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from app import models as m
from app.database import Base, DATABASE_URL, init_db, make_session
from app.routes import assignments, brands, employees, rosters
from app.services.scheduler import generate
from seed import build


def create_app(url: str = DATABASE_URL) -> FastAPI:
    engine, sessions = make_session(url)

    def load_sample():
        with sessions() as s:
            build(s)
            generate(s, 2027, 1)

    @asynccontextmanager
    async def lifespan(app):
        init_db(engine)
        with sessions() as s:
            empty = s.scalar(select(m.Employee).limit(1)) is None
        if empty:
            load_sample()
        yield

    app = FastAPI(title="Smart Roster Management", lifespan=lifespan)
    app.state.sessions = sessions

    for module in (employees, brands, assignments):
        for router in module.routers:
            app.include_router(router)
    app.include_router(rosters.router)

    @app.post("/api/reset", tags=["demo"])
    def reset():
        """Restore the sample data. Disable with ALLOW_RESET=0."""
        if os.getenv("ALLOW_RESET", "1") != "1":
            raise HTTPException(403, "Reset is disabled on this server (ALLOW_RESET=0).")
        Base.metadata.drop_all(engine)
        init_db(engine)
        load_sample()
        return {"reset": True}

    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if dist.exists():
        app.mount("/", StaticFiles(directory=dist, html=True), name="ui")
    return app


app = create_app()
