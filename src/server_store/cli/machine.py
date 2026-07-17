from datetime import date
from decimal import Decimal
from typing import Annotated

import typer
from rich.table import Table

from server_store.models import MachineStatus
from server_store.seed_suggestions import known_accessories, known_specs
from server_store.services import machines
from server_store.services.receiving import DiskLine, ExtraLine, RamLine, receive_machine
from server_store.cli.util import console, err_console, session_scope

app = typer.Typer(help="Manage barebone/chassis machines you've bought for refurbishment.")


@app.command("add")
def add(
    manufacturer: Annotated[str, typer.Option()],
    model: Annotated[str, typer.Option()],
    form_factor: Annotated[str | None, typer.Option()] = None,
    cpu_sockets: Annotated[int | None, typer.Option(help="Auto-filled for known models if omitted")] = None,
    ram_slots: Annotated[int | None, typer.Option(help="Auto-filled for known models if omitted")] = None,
    drive_bays: Annotated[int | None, typer.Option()] = None,
    bay_size: Annotated[str | None, typer.Option(help='2.5", 3.5", or mixed - varies per unit')] = None,
    psu: Annotated[str | None, typer.Option(help="Free-text override; omit to derive from --psu-count/--psu-watts")] = None,
    psu_count: Annotated[int | None, typer.Option(help="1, 2, or 4")] = None,
    psu_watts: Annotated[int | None, typer.Option()] = None,
    spec_notes: Annotated[str | None, typer.Option()] = None,
    serial_number: Annotated[str | None, typer.Option()] = None,
    condition: Annotated[str | None, typer.Option()] = None,
    purchase_price: Annotated[float | None, typer.Option()] = None,
    purchase_date: Annotated[str | None, typer.Option(help="ISO format, e.g. 2026-07-13")] = None,
    source: Annotated[str | None, typer.Option()] = None,
) -> None:
    """Add a new machine (barebone/chassis) with its spec.

    CPU socket and RAM slot counts are fixed by the chassis design, so for a
    handful of common Dell/HP/Lenovo/Supermicro models they're filled in
    automatically when you don't pass --cpu-sockets/--ram-slots yourself.
    """
    spec = known_specs(manufacturer, model)
    if spec:
        if cpu_sockets is None:
            cpu_sockets = spec.get("cpu_sockets")
        if ram_slots is None:
            ram_slots = spec.get("ram_slots")
        console.print(f"[dim]Using known spec for {manufacturer} {model}: {spec} (override with --cpu-sockets/--ram-slots)[/dim]")

    with session_scope() as session:
        machine = machines.add_machine(
            session,
            manufacturer=manufacturer,
            model=model,
            form_factor=form_factor,
            cpu_sockets=cpu_sockets,
            ram_slots=ram_slots,
            drive_bays=drive_bays,
            bay_size=bay_size,
            psu=psu,
            psu_count=psu_count,
            psu_watts=psu_watts,
            spec_notes=spec_notes,
            serial_number=serial_number,
            condition=condition,
            purchase_price=Decimal(str(purchase_price)) if purchase_price is not None else None,
            purchase_date=date.fromisoformat(purchase_date) if purchase_date else None,
            source=source,
        )
        console.print(f"[green]Added machine #{machine.id}[/green]: {machine.manufacturer} {machine.model}")


def _split_pipe_fields(raw: str, *, min_fields: int, max_fields: int, usage: str) -> list[str]:
    """Split 'a|b|c' into exactly max_fields parts, padding missing trailing
    fields with '' - or raise a clear error instead of a raw unpack crash if
    there are too few required fields or too many fields altogether (e.g. an
    extra stray '|')."""
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) < min_fields or len(parts) > max_fields:
        raise typer.BadParameter(f"'{raw}': expected {usage} ({len(parts)} field(s) found)")
    return parts + [""] * (max_fields - len(parts))


def _parse_ram(raw: str, *, default_module_type: str | None = None) -> RamLine:
    usage = "'qty|capacity_gb|speed_mhz|module_type|module_form|ecc|manufacturer'"
    qty, capacity, speed, module_type, module_form, ecc, manufacturer = _split_pipe_fields(
        raw, min_fields=2, max_fields=7, usage=usage
    )
    # Servers are assumed RDIMM/ECC; only an explicit negative opts out.
    ecc_bool = ecc.strip().lower() not in ("no", "false", "0", "non-ecc")
    try:
        return RamLine(
            quantity=int(qty),
            capacity_gb=int(capacity),
            speed_mhz=int(speed) if speed else None,
            module_type=module_type or default_module_type,
            module_form=module_form or "RDIMM",
            ecc=ecc_bool,
            manufacturer=manufacturer or "Unknown",
        )
    except ValueError as exc:
        raise typer.BadParameter(f"--ram '{raw}': qty and capacity_gb must be numbers") from exc


def _parse_disk(raw: str) -> DiskLine:
    usage = (
        "'qty|capacity_gb|interface|media_type|rpm|manufacturer' (media_type/rpm default "
        "from capacity if omitted - e.g. 300/600GB -> 15K/10K SAS HDD, 1TB+ -> 7.2K, typical SSD sizes -> SSD)"
    )
    qty, capacity, interface, media_type, rpm, manufacturer = _split_pipe_fields(
        raw, min_fields=2, max_fields=6, usage=usage
    )
    try:
        return DiskLine(
            quantity=int(qty),
            capacity_gb=int(capacity),
            interface=interface or None,
            media_type=media_type.upper() or None,
            rpm=int(rpm) if rpm else None,
            manufacturer=manufacturer or "Unknown",
        )
    except ValueError as exc:
        raise typer.BadParameter(f"--disk '{raw}': qty, capacity_gb, and rpm must be numbers") from exc


def _parse_extra(raw: str, *, category: str | None = None) -> ExtraLine:
    if category is not None:
        manufacturer, model, qty = _split_pipe_fields(raw, min_fields=2, max_fields=3, usage="'manufacturer|model|qty'")
        cat = category
    else:
        cat, manufacturer, model, qty = _split_pipe_fields(
            raw, min_fields=3, max_fields=4, usage="'category|manufacturer|model|qty'"
        )
    try:
        return ExtraLine(category=cat, manufacturer=manufacturer, model=model, quantity=int(qty) if qty else 1)
    except ValueError as exc:
        raise typer.BadParameter(f"'{raw}': qty must be a number") from exc


@app.command("receive")
def receive(
    manufacturer: Annotated[str, typer.Option()],
    model: Annotated[str, typer.Option()],
    config_name: Annotated[str | None, typer.Option(help="Defaults to '<manufacturer> <model> - as received'")] = None,
    sale_price: Annotated[float | None, typer.Option()] = None,
    cpu: Annotated[
        str | None, typer.Option(help="'manufacturer|model|qty' - qty defaults to the known CPU socket count")
    ] = None,
    ram: Annotated[
        list[str],
        typer.Option(
            help="Repeatable. 'qty|capacity_gb|speed_mhz|module_type|module_form|ecc|manufacturer' "
            "(module_type defaults to the known DDR generation for this model; module_form defaults "
            "to RDIMM; ecc defaults to true - servers are assumed RDIMM/ECC)"
        ),
    ] = [],
    disk: Annotated[
        list[str],
        typer.Option(
            help="Repeatable. 'qty|capacity_gb|interface|media_type|rpm|manufacturer' "
            "(media_type/rpm default from capacity if omitted)"
        ),
    ] = [],
    nic: Annotated[str | None, typer.Option(help="'manufacturer|model'")] = None,
    raid: Annotated[str | None, typer.Option(help="'manufacturer|model'")] = None,
    extra: Annotated[list[str], typer.Option(help="Repeatable. 'category|manufacturer|model|qty'")] = [],
    condition: Annotated[str | None, typer.Option()] = None,
    purchase_price: Annotated[float | None, typer.Option()] = None,
    purchase_date: Annotated[str | None, typer.Option(help="ISO format, e.g. 2026-07-13")] = None,
    source: Annotated[str | None, typer.Option()] = None,
    drive_bays: Annotated[int | None, typer.Option(help="Used to validate disk quantity doesn't exceed it")] = None,
    bay_size: Annotated[str | None, typer.Option(help='2.5", 3.5", or mixed')] = None,
) -> None:
    """Add a machine and everything it came installed with - CPU, RAM, disks,
    a NIC/daughter card, a RAID card, and any other non-standard cards - in
    one shot. Builds a draft config on the machine with it all allocated.

    Example (module_form/ecc omitted below since RDIMM/ECC is the default for ram):

      store machine receive --manufacturer Dell --model "PowerEdge R730" \\
        --cpu "Intel|Xeon E5-2690 v4" \\
        --ram "8|32|2666||||Samsung" --ram "8|16|2666||||Samsung" \\
        --disk "8|600|SAS||||Seagate" \\
        --nic "Dell|Broadcom 5720 QP 1GbE NDC" --raid "Dell|PERC H730" \\
        --extra "gpu|NVIDIA|Tesla P4|1"
    """
    spec = known_specs(manufacturer, model)
    cpu_sockets = spec.get("cpu_sockets") if spec else None
    ram_slots = spec.get("ram_slots") if spec else None
    ram_type = spec.get("ram_type") if spec else None
    if spec:
        console.print(f"[dim]Using known spec for {manufacturer} {model}: {spec}[/dim]")
        accessories = known_accessories(manufacturer, model)
        if accessories and accessories.get("cpus"):
            console.print(f"[dim]Commonly fitted CPUs: {', '.join(accessories['cpus'])}[/dim]")

    try:
        cpu_line = _parse_extra(cpu, category="cpu") if cpu else None
        if cpu_line is not None and cpu is not None and cpu.count("|") < 2 and cpu_sockets:
            cpu_line.quantity = cpu_sockets
        ram_lines = [_parse_ram(r, default_module_type=ram_type) for r in ram]
        disk_lines = [_parse_disk(d) for d in disk]
        nic_line = _parse_extra(nic, category="nic") if nic else None
        raid_line = _parse_extra(raid, category="raid_card") if raid else None
        extra_lines = [_parse_extra(e) for e in extra]
    except typer.BadParameter as exc:
        err_console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc

    with session_scope() as session:
        machine, config = receive_machine(
            session,
            machine_kwargs=dict(
                manufacturer=manufacturer,
                model=model,
                cpu_sockets=cpu_sockets,
                ram_slots=ram_slots,
                drive_bays=drive_bays,
                bay_size=bay_size,
                condition=condition,
                purchase_price=Decimal(str(purchase_price)) if purchase_price is not None else None,
                purchase_date=date.fromisoformat(purchase_date) if purchase_date else None,
                source=source,
            ),
            cpu=cpu_line,
            config_name=config_name or f"{manufacturer} {model} - as received",
            sale_price=Decimal(str(sale_price)) if sale_price is not None else None,
            ram_lines=ram_lines,
            disk_lines=disk_lines,
            nic=nic_line,
            raid_card=raid_line,
            extras=extra_lines,
        )
        console.print(f"[green]Received machine #{machine.id}[/green]: {machine.manufacturer} {machine.model}")
        console.print(f"[green]Built config #{config.id}[/green]: {config.name} with {len(config.parts)} part line(s)")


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
        console.print(f"  CPU sockets: {m.cpu_sockets or '-'}  RAM slots: {m.ram_slots or '-'}")
        console.print(f"  Drive bays: {m.drive_bays or '-'}  Bay size: {m.bay_size or '-'}")
        console.print(f"  PSU: {m.psu or '-'}")
        console.print(f"  Serial: {m.serial_number or '-'}  Condition: {m.condition or '-'}")
        console.print(f"  Purchased: {m.purchase_date or '-'} for {m.purchase_price if m.purchase_price is not None else '-'} from {m.source or '-'}")
        console.print(f"  Status: {m.status.value}")
        if m.spec_notes:
            console.print(f"  Notes: {m.spec_notes}")


@app.command("edit")
def edit(
    machine_id: Annotated[int, typer.Argument()],
    manufacturer: Annotated[str | None, typer.Option()] = None,
    model: Annotated[str | None, typer.Option()] = None,
    form_factor: Annotated[str | None, typer.Option()] = None,
    cpu_sockets: Annotated[int | None, typer.Option()] = None,
    ram_slots: Annotated[int | None, typer.Option()] = None,
    drive_bays: Annotated[int | None, typer.Option()] = None,
    bay_size: Annotated[str | None, typer.Option()] = None,
    psu: Annotated[str | None, typer.Option()] = None,
    psu_count: Annotated[int | None, typer.Option()] = None,
    psu_watts: Annotated[int | None, typer.Option()] = None,
    spec_notes: Annotated[str | None, typer.Option()] = None,
    serial_number: Annotated[str | None, typer.Option()] = None,
    condition: Annotated[str | None, typer.Option()] = None,
    purchase_price: Annotated[float | None, typer.Option()] = None,
    purchase_date: Annotated[str | None, typer.Option(help="ISO format, e.g. 2026-07-13")] = None,
    source: Annotated[str | None, typer.Option()] = None,
) -> None:
    """Edit a machine. Only pass the options for fields you want to change;
    each changed field is recorded in its history (see `store machine history`)."""
    updates: dict = {}
    for name, value in (
        ("manufacturer", manufacturer),
        ("model", model),
        ("form_factor", form_factor),
        ("cpu_sockets", cpu_sockets),
        ("ram_slots", ram_slots),
        ("drive_bays", drive_bays),
        ("bay_size", bay_size),
        ("psu", psu),
        ("psu_count", psu_count),
        ("psu_watts", psu_watts),
        ("spec_notes", spec_notes),
        ("serial_number", serial_number),
        ("condition", condition),
        ("source", source),
    ):
        if value is not None:
            updates[name] = value
    if purchase_price is not None:
        updates["purchase_price"] = Decimal(str(purchase_price))
    if purchase_date is not None:
        updates["purchase_date"] = date.fromisoformat(purchase_date)

    if not updates:
        err_console.print("[yellow]No fields provided - nothing to update.[/yellow]")
        raise typer.Exit(code=1)

    with session_scope() as session:
        machine = machines.update_machine(session, machine_id, **updates)
        console.print(f"[green]Updated machine #{machine.id}[/green]: {machine.manufacturer} {machine.model} ({len(updates)} field(s) submitted)")


@app.command("history")
def history(machine_id: Annotated[int, typer.Argument()]) -> None:
    """Show the edit history for a machine."""
    with session_scope() as session:
        m = machines.get_machine(session, machine_id)
        table = Table(title=f"History for machine #{m.id}")
        for col in ("Changed at", "Field", "Old value", "New value"):
            table.add_column(col)
        for h in m.history:
            table.add_row(str(h.changed_at), h.field, h.old_value or "-", h.new_value or "-")
        console.print(table)
