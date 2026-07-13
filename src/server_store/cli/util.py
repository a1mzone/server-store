from collections.abc import Iterator
from contextlib import contextmanager

import typer
from rich.console import Console

from server_store.db import SessionLocal
from server_store.services.errors import ServiceError

console = Console()
err_console = Console(stderr=True)


@contextmanager
def session_scope() -> Iterator:
    session = SessionLocal()
    try:
        yield session
    except ServiceError as exc:
        err_console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc
    finally:
        session.close()
