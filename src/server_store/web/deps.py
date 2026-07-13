from collections.abc import Iterator

from sqlalchemy.orm import Session

from server_store.db import SessionLocal


def get_db() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
