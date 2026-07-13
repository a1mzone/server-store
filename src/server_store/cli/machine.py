from datetime import date
from decimal import Decimal
from typing import Annotated

import typer
from rich.table import Table

from server_store.models import MachineStatus
from server_store.services import machines
from server_store.cli.util import console, session_scope

app = typer.Typer(help="Manage barebone/chassis machines you've bought for refurbishment.")


@app.command("add")
def add(
    manufacturer: Annotated[str, typer.Option()],
    model: Annotated[str, typer.Option()],
    form_factor: Annotated[str | None, typer.Option()] = None,
    cpu_sockets: Annotated[int | None, typer.Option()] = None,
    ram_slots: Annotated[int | None, typer.Option()] = None,
    drive_bays: Annotated[int | None, typer.Option()] = None,
    psu: Annotated[str | None, typer.Option()] = None,
    spec_notes: Annotated[str | None, typer.Option()] = None,
    serial_number: Annotated[str | None, typer.Option()] = None,
    condition: Annotated[str | None, typer.Option()] = None,
    purchase_price: Annotated[float | None, typer.Option()] = None,
    purchase_date: Annotated[str | None, typer.Option(help="ISO format, e.g. 2026-07-13")] = None,
    source: Annotated[str | None, typer.Option()] = None,
) -> None:
    """Add a new machine (barebone/chassis) with its spec."""
    with session_scope() as session:
        machine = machines.add_machine(
            session,
            manufacturer=manufacturer,
            model=model,
            form_factor=form_factor,
            cpu_sockets=cpu_sockets,
            ram_slots=ram_slots,
            drive_bays=drive_bays,
            psu=psu,
            spec_notes=spec_notes,
            serial_number=serial_number,
            condition=condition,
            purchase_price=Decimal(str(purchase_price)) if purchase_price is not None else None,
            purchase_date=date.fromisoformat(purchase_date) if purchase_date else None,
            source=source,
        )
        console.print(f"[green]Added machine #{machine.id}[/green]: {machine.manufacturer} {machine.model}")


@app.command("list")
def list_(
    status: Annotated[MachineStatus | None, typer.Option()] = None,
) -> None:
    """List machines."""
    with session_scope() as session:
        rows = machines.list_machines(session, status=status)
        table = Table(title="Machines")
        for col in ("ID", "Manufacturer", "Model", "Form Factor", "Status", "Condition", "Purchase Price"):
            table.add_column(col)
        for m in rows:
            table.add_row(
                str(m.id),
                m.manufacturer,
                m.model,
                m.form_factor or "",
                m.status.value,
                m.condition or "",
                f"{m.purchase_price:.2f}" if m.purchase_price is not None else "",
            )
        console.print(table)


@app.command("show")
def show(machine_id: Annotated[int, typer.Argument()]) -> None:
    """Show a single machine's spec."""
    with session_scope() as session:
        m = machines.get_machine(session, machine_id)
        console.print(f"[bold]Machine #{m.id}[/bold]: {m.manufacturer} {m.model}")
        console.print(f"  Form factor: {m.form_factor or '-'}")
        console.print(f"  CPU sockets: {m.cpu_sockets or '-'}  RAM slots: {m.ram_slots or '-'}  Drive bays: {m.drive_bays or '-'}")
        console.print(f"  PSU: {m.psu or '-'}")
        console.print(f"  Serial: {m.serial_number or '-'}  Condition: {m.condition or '-'}")
        console.print(f"  Purchased: {m.purchase_date or '-'} for {m.purchase_price if m.purchase_price is not None else '-'} from {m.source or '-'}")
        console.print(f"  Status: {m.status.value}")
        if m.spec_notes:
            console.print(f"  Notes: {m.spec_notes}")
