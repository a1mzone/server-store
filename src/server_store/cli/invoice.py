from typing import Annotated

import typer
from rich.table import Table

from server_store.invoicing.pdf import generate_invoice_pdf
from server_store.services import invoices
from server_store.cli.util import console, session_scope

app = typer.Typer(help="View and generate invoices.")


@app.command("list")
def list_() -> None:
    """List invoices."""
    with session_scope() as session:
        rows = invoices.list_invoices(session)
        table = Table(title="Invoices")
        for col in ("ID", "Internal #", "External #", "Order", "Issue Date", "Due Date", "Status", "PDF"):
            table.add_column(col)
        for inv in rows:
            table.add_row(
                str(inv.id),
                inv.internal_number,
                inv.external_number or "",
                str(inv.order_id),
                str(inv.issue_date),
                str(inv.due_date) if inv.due_date else "",
                inv.status.value,
                inv.pdf_path or "",
            )
        console.print(table)


@app.command("show")
def show(invoice_id: Annotated[int, typer.Argument()]) -> None:
    """Show a single invoice."""
    with session_scope() as session:
        inv = invoices.get_invoice(session, invoice_id)
        console.print(f"[bold]Invoice {inv.internal_number}[/bold] ({inv.status.value})")
        console.print(f"  External #: {inv.external_number or '-'}")
        console.print(f"  Order: #{inv.order_id}")
        console.print(f"  Issued: {inv.issue_date}  Due: {inv.due_date or '-'}")
        console.print(f"  PDF: {inv.pdf_path or 'not generated yet'}")


@app.command("generate")
def generate(invoice_id: Annotated[int, typer.Argument()]) -> None:
    """Generate (or regenerate) the PDF for an invoice."""
    with session_scope() as session:
        path = generate_invoice_pdf(session, invoice_id)
        console.print(f"[green]Generated[/green] {path}")
