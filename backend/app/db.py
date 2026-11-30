from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings


class Base(DeclarativeBase):
    pass


_kw = {}
if settings.database_url.startswith("sqlite"):
    _kw = {"connect_args": {"check_same_thread": False}}
    if settings.database_url == "sqlite://":
        _kw["poolclass"] = StaticPool
engine = create_engine(settings.database_url, pool_pre_ping=True, **_kw)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db() -> None:
    from app import models  # noqa: F401
    Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
