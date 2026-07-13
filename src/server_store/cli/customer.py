from typing import Annotated

import typer
from rich.table import Table

from server_store.services import customers
from server_store.cli.util import console, session_scope

app = typer.Typer(help="Manage customers.")


@app.command("add")
def add(
    name: Annotated[str, typer.Option()],
    email: Annotated[str | None, typer.Option()] = None,
    phone: Annotated[str | None, typer.Option()] = None,
    company: Annotated[str | None, typer.Option()] = None,
    address: Annotated[str | None, typer.Option()] = None,
    bobshop_username: Annotated[str | None, typer.Option()] = None,
    notes: Annotated[str | None, typer.Option()] = None,
) -> None:
    """Add a customer."""
    with session_scope() as session:
        customer = customers.add_customer(
            session,
            name=name,
            email=email,
            phone=phone,
            company=company,
            address=address,
            bobshop_username=bobshop_username,
            notes=notes,
        )
        console.print(f"[green]Added customer #{customer.id}[/green]: {customer.name}")


@app.command("list")
def list_() -> None:
    """List customers."""
    with session_scope() as session:
        rows = customers.list_customers(session)
        table = Table(title="Customers")
        for col in ("ID", "Name", "Email", "Phone", "Company", "Bobshop username"):
            table.add_column(col)
        for c in rows:
            table.add_row(str(c.id), c.name, c.email or "", c.phone or "", c.company or "", c.bobshop_username or "")
        console.print(table)
