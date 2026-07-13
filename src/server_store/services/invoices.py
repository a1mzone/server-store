from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from server_store.models import Invoice, Order
from server_store.services import numbering
from server_store.services.errors import NotFoundError


def create_invoice(
    session: Session,
    *,
    order_id: int,
    external_number: str | None = None,
    due_in_days: int = 14,
) -> Invoice:
    order = session.get(Order, order_id)
    if order is None:
        raise NotFoundError(f"order {order_id} not found")

    internal_number = numbering.next_internal_invoice_number(session)
    issue_date = date.today()
    invoice = Invoice(
        order_id=order_id,
        internal_number=internal_number,
        external_number=external_number,
        issue_date=issue_date,
        due_date=issue_date + timedelta(days=due_in_days),
    )
    session.add(invoice)
    session.commit()
    session.refresh(invoice)
    return invoice


def get_invoice(session: Session, invoice_id: int) -> Invoice:
    invoice = session.get(Invoice, invoice_id)
    if invoice is None:
        raise NotFoundError(f"invoice {invoice_id} not found")
    return invoice


def set_pdf_path(session: Session, invoice_id: int, pdf_path: str) -> Invoice:
    invoice = get_invoice(session, invoice_id)
    invoice.pdf_path = pdf_path
    session.commit()
    session.refresh(invoice)
    return invoice


def list_invoices(session: Session) -> list[Invoice]:
    return list(session.scalars(select(Invoice).order_by(Invoice.id)))
