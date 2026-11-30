from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import SessionLocal, init_db
from app.routers import alerts, calls, health, patients, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    from app.seed import seed
    with SessionLocal() as db:
        seed(db)
    from app.services import warmup
    warmup.start()
    yield


app = FastAPI(title="Anvaya API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origins, allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?", allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(patients.router)
app.include_router(alerts.router)
app.include_router(calls.router)
app.include_router(reports.router)
