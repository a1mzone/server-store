from typing import Annotated

import typer

from server_store.cli.util import console, err_console, session_scope
from server_store.services import db_admin
from server_store.settings import settings

app = typer.Typer(help="Reset/seed the database (careful - this can be a shared remote database).")


def _db_host() -> str:
    """Extract just host[/dbname] from DATABASE_URL for display - never the credentials."""
    url = settings.database_url
    if "@" in url:
        return url.split("@", 1)[1].split("?", 1)[0]
    return url


@app.command("reset")
def reset(
    yes: Annotated[bool, typer.Option("--yes", help="Skip the confirmation prompt")] = False,
    seed: Annotated[bool, typer.Option(help="Bootstrap baseline catalog data after resetting")] = True,
) -> None:
    """Permanently delete ALL data (machines, parts, inventory, configs,
    customers, orders, invoices, history). Schema/migrations are untouched."""
    host = _db_host()
    err_console.print(f"[bold red]This will permanently delete ALL data on:[/bold red] {host}")
    if not yes and not typer.confirm("Are you sure you want to continue?"):
        err_console.print("Aborted.")
        raise typer.Exit(code=1)

    with session_scope() as session:
        db_admin.reset_database(session)
        console.print(f"[green]Database reset[/green] on {host}")
        if seed:
            count = db_admin.seed_catalog(session)
            console.print(f"[green]Seeded {count} baseline catalog part(s)[/green] (common CPU/NIC/RAID models)")


@app.command("seed")
def seed_cmd() -> None:
    """Bootstrap baseline catalog data (common CPU/NIC/RAID card models) without deleting anything. Idempotent."""
    with session_scope() as session:
        count = db_admin.seed_catalog(session)
        console.print(f"[green]Seeded {count} baseline catalog part(s)[/green] (existing parts were reused, not duplicated)")
