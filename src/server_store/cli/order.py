from decimal import Decimal
from typing import Annotated

import typer
from rich.table import Table

from server_store.services import orders
from server_store.cli.util import console, session_scope

app = typer.Typer(help="Sell configs to customers.")


@app.command("sell")
def sell(
    config_id: Annotated[int, typer.Option()],
    customer_id: Annotated[int, typer.Option()],
    unit_price: Annotated[float | None, typer.Option(help="Overrides the config's sale price")] = None,
    external_ref: Annotated[str | None, typer.Option(help="e.g. Bobshop order id")] = None,
    due_in_days: Annotated[int, typer.Option()] = 14,
) -> None:
    """Sell a config: creates the order + invoice and removes it from sellable inventory."""
    with session_scope() as session:
        order, invoice = orders.sell_config(
            session,
            config_id=config_id,
            customer_id=customer_id,
            unit_price=Decimal(str(unit_price)) if unit_price is not None else None,
            external_ref=external_ref,
            due_in_days=due_in_days,
        )
        console.print(f"[green]Sold[/green] config {config_id} on order #{order.id}")
        console.print(f"  Invoice: {invoice.internal_number} (external ref: {invoice.external_number or '-'})")


@app.command("list")
def list_() -> None:
    """List orders."""
    with session_scope() as session:
        rows = orders.list_orders(session)
        table = Table(title="Orders")
        for col in ("ID", "Customer", "Date", "External Ref", "Status", "Total"):
            table.add_column(col)
        for o in rows:
            total = sum((line.unit_price * line.quantity for line in o.lines), Decimal("0"))
            table.add_row(
                str(o.id), o.customer.name, str(o.order_date), o.external_ref or "", o.status.value, f"{total:.2f}"
            )
        console.print(table)


@app.command("show")
def show(order_id: Annotated[int, typer.Argument()]) -> None:
    """Show an order's line items and invoice."""
    with session_scope() as session:
        o = orders.get_order(session, order_id)
        console.print(f"[bold]Order #{o.id}[/bold] - {o.customer.name} ({o.status.value})")
        console.print(f"  Date: {o.order_date}  External ref: {o.external_ref or '-'}")
        table = Table(title="Line items")
        for col in ("Config", "Quantity", "Unit Price"):
            table.add_column(col)
        for line in o.lines:
            table.add_row(line.config.name, str(line.quantity), f"{line.unit_price:.2f}")
        console.print(table)
        if o.invoice:
            console.print(f"  Invoice: {o.invoice.internal_number} due {o.invoice.due_date} ({o.invoice.status.value})")
