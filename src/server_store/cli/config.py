from decimal import Decimal
from typing import Annotated

import typer
from rich.table import Table

from server_store.models import ConfigStatus
from server_store.services import configs
from server_store.services import machines as machines_service
from server_store.services.ram_planner import plan_ram
from server_store.services.errors import NotFoundError
from server_store.cli.util import console, err_console, session_scope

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


@app.command("ram-plan")
def ram_plan(
    total_gb: Annotated[int, typer.Option(help="Target total RAM in GB, e.g. 512")],
    machine_id: Annotated[int | None, typer.Option(help="Look up RAM slot count from this machine")] = None,
    slots: Annotated[int | None, typer.Option(help="Override/-provide RAM slot count directly")] = None,
) -> None:
    """Suggest module-size/quantity combinations that add up to a target RAM total.

    Prefers a single module size (e.g. 16 x 32GB); falls back to a mix of two
    sizes when the target doesn't divide evenly into any single size.
    """
    with session_scope() as session:
        resolved_slots = slots
        if machine_id is not None:
            try:
                machine = machines_service.get_machine(session, machine_id)
            except NotFoundError as exc:
                err_console.print(f"[bold red]Error:[/bold red] {exc}")
                raise typer.Exit(code=1) from exc
            if machine.ram_slots is None and resolved_slots is None:
                err_console.print(f"[bold red]Error:[/bold red] machine {machine_id} has no ram_slots set; pass --slots")
                raise typer.Exit(code=1)
            resolved_slots = resolved_slots or machine.ram_slots

        if resolved_slots is None:
            err_console.print("[bold red]Error:[/bold red] pass --slots or --machine-id")
            raise typer.Exit(code=1)

        plans = plan_ram(total_gb, resolved_slots)
        if not plans:
            console.print(f"No combination of standard module sizes reaches {total_gb}GB within {resolved_slots} slots.")
            return

        table = Table(title=f"{total_gb}GB across up to {resolved_slots} slots")
        for col in ("Modules", "Slots used", "Type"):
            table.add_column(col)
        for p in plans:
            table.add_row(p.label(), f"{p.slots_used}/{resolved_slots}", "mixed" if p.mixed else "uniform")
        console.print(table)
