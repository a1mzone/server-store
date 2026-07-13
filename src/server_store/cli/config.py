from decimal import Decimal
from typing import Annotated

import typer
from rich.table import Table

from server_store.models import ConfigStatus
from server_store.services import configs
from server_store.cli.util import console, session_scope

app = typer.Typer(help="Build and manage sellable configs (a machine plus allocated parts).")


@app.command("create")
def create(
    name: Annotated[str, typer.Option()],
    machine_id: Annotated[int, typer.Option()],
    description: Annotated[str | None, typer.Option()] = None,
    sale_price: Annotated[float | None, typer.Option()] = None,
) -> None:
    """Start building a new config on top of a machine."""
    with session_scope() as session:
        config = configs.create_config(
            session,
            name=name,
            machine_id=machine_id,
            description=description,
            sale_price=Decimal(str(sale_price)) if sale_price is not None else None,
        )
        console.print(f"[green]Created config #{config.id}[/green]: {config.name} (draft)")


@app.command("allocate")
def allocate(
    config_id: Annotated[int, typer.Option()],
    part_id: Annotated[int, typer.Option()],
    quantity: Annotated[int, typer.Option()] = 1,
) -> None:
    """Pull parts out of spare-parts inventory into a config."""
    with session_scope() as session:
        configs.allocate_part(session, config_id=config_id, part_id=part_id, quantity=quantity)
        console.print(f"[green]Allocated[/green] {quantity}x part {part_id} to config {config_id}")


@app.command("deallocate")
def deallocate(
    config_id: Annotated[int, typer.Option()],
    part_id: Annotated[int, typer.Option()],
    quantity: Annotated[int, typer.Option()] = 1,
) -> None:
    """Undo an allocation, returning parts to spare-parts inventory."""
    with session_scope() as session:
        configs.deallocate_part(session, config_id=config_id, part_id=part_id, quantity=quantity)
        console.print(f"[green]Returned[/green] {quantity}x part {part_id} from config {config_id} to stock")


@app.command("available")
def available(config_id: Annotated[int, typer.Argument()]) -> None:
    """Mark a config as available for sale."""
    with session_scope() as session:
        config = configs.mark_available(session, config_id)
        console.print(f"[green]Config #{config.id} is now available[/green]")


@app.command("list")
def list_(status: Annotated[ConfigStatus | None, typer.Option()] = None) -> None:
    """List configs."""
    with session_scope() as session:
        rows = configs.list_configs(session, status=status)
        table = Table(title="Configs")
        for col in ("ID", "Name", "Machine", "Status", "Sale Price"):
            table.add_column(col)
        for c in rows:
            table.add_row(
                str(c.id),
                c.name,
                f"{c.machine.manufacturer} {c.machine.model}",
                c.status.value,
                f"{c.sale_price:.2f}" if c.sale_price is not None else "",
            )
        console.print(table)


@app.command("show")
def show(config_id: Annotated[int, typer.Argument()]) -> None:
    """Show a config's machine, allocated parts, and status."""
    with session_scope() as session:
        c = configs.get_config(session, config_id)
        console.print(f"[bold]Config #{c.id}[/bold]: {c.name} ({c.status.value})")
        console.print(f"  Machine: #{c.machine.id} {c.machine.manufacturer} {c.machine.model}")
        console.print(f"  Sale price: {c.sale_price if c.sale_price is not None else '-'}")
        table = Table(title="Allocated parts")
        for col in ("Part ID", "Category", "Part", "Quantity"):
            table.add_column(col)
        for cp in c.parts:
            table.add_row(str(cp.part_id), cp.part.category, f"{cp.part.manufacturer} {cp.part.model}", str(cp.quantity))
        console.print(table)
