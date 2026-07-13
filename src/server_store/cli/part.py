from typing import Annotated

import typer
from rich.table import Table

from server_store.services import parts
from server_store.cli.util import console, session_scope

app = typer.Typer(help="Manage the part catalog (CPU, RAM, disk, PSU, NIC, GPU, ...).")


@app.command("add")
def add(
    category: Annotated[str, typer.Option(help="cpu, ram, disk, psu, nic, gpu, raid_card, cable, other")],
    manufacturer: Annotated[str, typer.Option()],
    model: Annotated[str, typer.Option()],
    spec_notes: Annotated[str | None, typer.Option()] = None,
) -> None:
    """Add a part to the catalog (or reuse it if it already exists)."""
    with session_scope() as session:
        part = parts.get_or_create_part(
            session, category=category, manufacturer=manufacturer, model=model, spec_notes=spec_notes
        )
        console.print(f"[green]Part #{part.id}[/green]: {part.category} - {part.manufacturer} {part.model}")


@app.command("list")
def list_(category: Annotated[str | None, typer.Option()] = None) -> None:
    """List catalog parts."""
    with session_scope() as session:
        rows = parts.list_parts(session, category=category)
        table = Table(title="Parts")
        for col in ("ID", "Category", "Manufacturer", "Model"):
            table.add_column(col)
        for p in rows:
            table.add_row(str(p.id), p.category, p.manufacturer, p.model)
        console.print(table)
