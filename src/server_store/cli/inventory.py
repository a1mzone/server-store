from datetime import date
from decimal import Decimal
from typing import Annotated

import typer
from rich.table import Table

from server_store.services import inventory
from server_store.cli.util import console, session_scope

app = typer.Typer(help="Manage spare-parts stock levels.")


@app.command("stock")
def stock(
    part_id: Annotated[int, typer.Option()],
    quantity: Annotated[int, typer.Option()],
    unit_cost: Annotated[float | None, typer.Option()] = None,
    condition: Annotated[str | None, typer.Option()] = None,
    location: Annotated[str | None, typer.Option()] = None,
    acquired_date: Annotated[str | None, typer.Option(help="ISO format, e.g. 2026-07-13")] = None,
    notes: Annotated[str | None, typer.Option()] = None,
) -> None:
    """Add stock (a new lot) of a part into inventory."""
    with session_scope() as session:
        item = inventory.add_stock(
            session,
            part_id=part_id,
            quantity=quantity,
            unit_cost=Decimal(str(unit_cost)) if unit_cost is not None else None,
            condition=condition,
            location=location,
            acquired_date=date.fromisoformat(acquired_date) if acquired_date else None,
            notes=notes,
        )
        console.print(f"[green]Stocked lot #{item.id}[/green]: part {item.part_id} x{item.quantity_on_hand}")


@app.command("list")
def list_() -> None:
    """List all inventory lots."""
    with session_scope() as session:
        rows = inventory.list_inventory(session)
        table = Table(title="Inventory")
        for col in ("Lot ID", "Part", "Category", "Qty on hand", "Unit cost", "Condition", "Location"):
            table.add_column(col)
        for item in rows:
            table.add_row(
                str(item.id),
                f"{item.part.manufacturer} {item.part.model}",
                item.part.category,
                str(item.quantity_on_hand),
                f"{item.unit_cost:.2f}" if item.unit_cost is not None else "",
                item.condition or "",
                item.location or "",
            )
        console.print(table)


@app.command("level")
def level(part_id: Annotated[int, typer.Argument()]) -> None:
    """Show total stock level for a part."""
    with session_scope() as session:
        qty = inventory.stock_level(session, part_id)
        console.print(f"Part {part_id}: {qty} in stock")
