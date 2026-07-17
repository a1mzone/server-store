from typing import Annotated

import typer
from rich.table import Table

from server_store.services import parts
from server_store.cli.util import console, err_console, session_scope

app = typer.Typer(help="Manage the part catalog (CPU, RAM, disk, PSU, NIC, GPU, ...).")


def _print_similar(similar: list) -> None:
    table = Table(title="Similar existing parts")
    for col in ("ID", "Category", "Manufacturer", "Model"):
        table.add_column(col)
    for p in similar:
        table.add_row(str(p.id), p.category, p.manufacturer, p.model)
    err_console.print(table)


@app.command("add")
def add(
    category: Annotated[str, typer.Option(help="cpu, ram, disk, psu, nic, gpu, raid_card, cable, other")],
    manufacturer: Annotated[str, typer.Option()],
    model: Annotated[
        str | None, typer.Option(help="Free-text model. Omit for ram/disk if you pass structured spec options.")
    ] = None,
    capacity_gb: Annotated[int | None, typer.Option(help="ram/disk: capacity in GB, e.g. 32")] = None,
    speed_mhz: Annotated[int | None, typer.Option(help="ram: speed in MHz, e.g. 2666")] = None,
    module_type: Annotated[str | None, typer.Option(help="ram: DDR3, DDR4, DDR5")] = None,
    module_form: Annotated[
        str | None, typer.Option(help="ram: RDIMM, UDIMM, LRDIMM (defaults to RDIMM for ram)")
    ] = None,
    ecc: Annotated[
        bool | None, typer.Option("--ecc/--no-ecc", help="ram: ECC memory (defaults to ECC for ram)")
    ] = None,
    interface: Annotated[str | None, typer.Option(help='disk: SATA, SAS, "NVMe U.2", "NVMe PCIe"')] = None,
    media_type: Annotated[
        str | None, typer.Option(help="disk: SSD or HDD (defaults from --capacity-gb if omitted)")
    ] = None,
    rpm: Annotated[int | None, typer.Option(help="disk: 7200, 10000, or 15000 (HDD only; defaults from capacity)")] = None,
    cores: Annotated[int | None, typer.Option(help="cpu: core count")] = None,
    threads: Annotated[int | None, typer.Option(help="cpu: thread count")] = None,
    spec_notes: Annotated[str | None, typer.Option()] = None,
    confirm: Annotated[
        bool, typer.Option(help="Create a new part even though similar ones already exist")
    ] = False,
) -> None:
    """Add a part to the catalog (or reuse it if it already exists).

    For ram/disk, prefer the structured options (--capacity-gb, --speed-mhz, ...)
    over typing --model by hand: the label is generated consistently so
    "32GB DDR4 2666" and "32gb ddr4-2666" can't become two different parts.
    Server RAM is assumed RDIMM/ECC unless you pass --module-form/--no-ecc.
    """
    if category == "ram":
        if module_form is None:
            module_form = "RDIMM"
        if ecc is None:
            ecc = True

    if category == "disk" and capacity_gb and media_type is None:
        defaults = parts.infer_disk_defaults(capacity_gb)
        media_type = defaults["media_type"]
        rpm = rpm if rpm is not None else defaults["rpm"]
        console.print(f"[dim]Defaulting to {media_type}{f' {rpm}RPM' if rpm else ''} for {capacity_gb}GB - override with --media-type/--rpm[/dim]")

    with session_scope() as session:
        resolved_model = model or parts.derive_model_label(
            category,
            capacity_gb=capacity_gb,
            speed_mhz=speed_mhz,
            module_type=module_type,
            module_form=module_form,
            ecc=ecc,
            interface=interface,
            media_type=media_type,
            rpm=rpm,
            cores=cores,
            threads=threads,
        )
        if resolved_model is None:
            err_console.print(
                "[bold red]Error:[/bold red] pass --model, or structured spec options for this category "
                "(e.g. --capacity-gb --speed-mhz for ram)"
            )
            raise typer.Exit(code=1)

        exact = parts.find_exact_part(session, category=category, manufacturer=manufacturer, model=resolved_model)
        if exact is not None:
            console.print(f"[green]Reusing existing part #{exact.id}[/green]: {exact.category} - {exact.manufacturer} {exact.model}")
            return

        if not confirm:
            similar = parts.find_similar_parts(session, category=category, manufacturer=manufacturer, model=resolved_model)
            if similar:
                err_console.print(
                    f"[yellow]'{manufacturer} {resolved_model}' looks similar to existing part(s) below.[/yellow]"
                )
                _print_similar(similar)
                err_console.print(
                    "If one of these is the same part, use its ID (e.g. `store inventory stock --part-id N ...`). "
                    "To create a new part anyway, re-run with --confirm."
                )
                raise typer.Exit(code=1)

        part = parts.get_or_create_part(
            session,
            category=category,
            manufacturer=manufacturer,
            model=resolved_model,
            spec_notes=spec_notes,
            capacity_gb=capacity_gb,
            speed_mhz=speed_mhz,
            module_type=module_type,
            module_form=module_form,
            ecc=ecc,
            interface=interface,
            media_type=media_type,
            rpm=rpm,
            cores=cores,
            threads=threads,
        )
        console.print(f"[green]Added part #{part.id}[/green]: {part.category} - {part.manufacturer} {part.model}")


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


@app.command("find")
def find(query: Annotated[str, typer.Argument()]) -> None:
    """Search the part catalog by category/manufacturer/model before adding a new one."""
    with session_scope() as session:
        rows = parts.search_parts(session, query)
        table = Table(title=f"Parts matching '{query}'")
        for col in ("ID", "Category", "Manufacturer", "Model"):
            table.add_column(col)
        for p in rows:
            table.add_row(str(p.id), p.category, p.manufacturer, p.model)
        console.print(table)
