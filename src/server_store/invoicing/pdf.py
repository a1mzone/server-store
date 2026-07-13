from pathlib import Path

from fpdf import FPDF
from sqlalchemy.orm import Session

from server_store.models import Invoice
from server_store.services import invoices as invoices_service
from server_store.services.errors import NotFoundError
from server_store.settings import settings


def _line_total(unit_price, quantity) -> str:
    return f"{unit_price * quantity:.2f}"


def generate_invoice_pdf(session: Session, invoice_id: int) -> Path:
    invoice = session.get(Invoice, invoice_id)
    if invoice is None:
        raise NotFoundError(f"invoice {invoice_id} not found")

    order = invoice.order
    customer = order.customer

    pdf = FPDF(unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, settings.store_name, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for line in (settings.store_address, settings.store_email, settings.store_phone):
        if line:
            pdf.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, f"INVOICE {invoice.internal_number}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Issue date: {invoice.issue_date}", new_x="LMARGIN", new_y="NEXT")
    if invoice.due_date:
        pdf.cell(0, 6, f"Due date: {invoice.due_date}", new_x="LMARGIN", new_y="NEXT")
    if invoice.external_number:
        pdf.cell(0, 6, f"External reference: {invoice.external_number}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Order: #{order.id}", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 6, "Bill to", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 5, customer.name, new_x="LMARGIN", new_y="NEXT")
    for line in (customer.company, customer.email, customer.phone, customer.address):
        if line:
            pdf.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(8)
    col_widths = (95, 20, 35, 35)
    headers = ("Description", "Qty", "Unit Price", "Line Total")
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_fill_color(230, 230, 230)
    for header, width in zip(headers, col_widths):
        pdf.cell(width, 8, header, border=1, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    total = 0
    line_height = 6
    for line in order.lines:
        config = line.config
        description = f"{config.name} ({config.machine.manufacturer} {config.machine.model})"
        num_lines = pdf.multi_cell(col_widths[0], line_height, description, border=0, dry_run=True, output="LINES")
        row_height = line_height * max(len(num_lines), 1)

        y_before = pdf.get_y()
        x_before = pdf.get_x()
        pdf.multi_cell(col_widths[0], line_height, description, border=1)
        pdf.set_xy(x_before + col_widths[0], y_before)
        pdf.cell(col_widths[1], row_height, str(line.quantity), border=1)
        pdf.cell(col_widths[2], row_height, f"{line.unit_price:.2f}", border=1)
        pdf.cell(col_widths[3], row_height, _line_total(line.unit_price, line.quantity), border=1)
        pdf.ln(row_height)

        parts_desc = ", ".join(f"{cp.quantity}x {cp.part.manufacturer} {cp.part.model}" for cp in config.parts)
        if parts_desc:
            pdf.set_font("Helvetica", "I", 8)
            pdf.set_text_color(90, 90, 90)
            pdf.multi_cell(sum(col_widths), 5, f"   Includes: {parts_desc}")
            pdf.set_text_color(0, 0, 0)
            pdf.set_font("Helvetica", "", 10)

        total += line.unit_price * line.quantity

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(sum(col_widths[:3]), 8, "Total", border=0, align="R")
    pdf.cell(col_widths[3], 8, f"{total:.2f}", border=1, align="C")
    pdf.ln(12)

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(110, 110, 110)
    pdf.multi_cell(0, 5, f"Status: {invoice.status.value}")

    settings.invoice_output_dir.mkdir(parents=True, exist_ok=True)
    out_path = settings.invoice_output_dir / f"{invoice.internal_number}.pdf"
    pdf.output(str(out_path))

    invoices_service.set_pdf_path(session, invoice_id, str(out_path))
    return out_path
