from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        kwargs: dict = {"connect_args": {"check_same_thread": False}}
        if url in ("sqlite://", "sqlite:///:memory:"):
            kwargs["poolclass"] = StaticPool  # one shared in-memory DB (tests)
        engine = create_engine(url, **kwargs)
    else:
        engine = create_engine(url, pool_pre_ping=True)
    from practice_relay.data import models  # noqa: F401  (register tables)

    Base.metadata.create_all(engine)
    return engine


def make_session_factory(engine: Engine) -> sessionmaker:
    return sessionmaker(bind=engine, expire_on_commit=False)


def next_id(session, column, prefix: str) -> str:
    """Next id in a `<prefix>_<n>` sequence, e.g. int_057, continuing the sample data."""
    import re

    from sqlalchemy import select

    nums = [
        int(m.group(1))
        for v in session.scalars(select(column))
        if (m := re.fullmatch(rf"{prefix}_(\d+)", v))
    ]
    return f"{prefix}_{(max(nums, default=0) + 1):03d}"
