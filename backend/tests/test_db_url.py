from app.db import _normalize


def test_supabase_urls_get_psycopg_driver():
    assert _normalize("postgres://u:p@h:5432/db") == "postgresql+psycopg://u:p@h:5432/db"
    assert _normalize("postgresql://u:p@h:5432/db") == "postgresql+psycopg://u:p@h:5432/db"
    assert _normalize("postgresql+psycopg://u:p@db:5432/x") == "postgresql+psycopg://u:p@db:5432/x"
    assert _normalize("sqlite://") == "sqlite://"
