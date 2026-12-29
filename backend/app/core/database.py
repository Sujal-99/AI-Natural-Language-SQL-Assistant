from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import settings


def _make_engine(url: str, readonly_sqlite: bool = False):
    connect_args = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if readonly_sqlite:
            # Open SQLite analytics DB in strict read-only mode when executing queries
            path_part = url.replace("sqlite:///", "", 1)
            return create_engine(
                f"sqlite:///file:{path_part}?mode=ro&uri=true",
                connect_args={**connect_args, "uri": True},
                pool_pre_ping=True,
            )
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True)


app_engine = _make_engine(settings.APP_DATABASE_URL, readonly_sqlite=False)
AppSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=app_engine)

analytics_rw_engine = _make_engine(settings.ANALYTICS_DATABASE_URL, readonly_sqlite=False)


def get_analytics_ro_engine(database_url: str | None = None):
    target_url = database_url or settings.ANALYTICS_DATABASE_URL
    return _make_engine(target_url, readonly_sqlite=target_url.startswith("sqlite"))


class Base(DeclarativeBase):
    pass


def get_app_db():
    db = AppSessionLocal()
    try:
        yield db
    finally:
        db.close()
