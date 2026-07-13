from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session

from server_store.invoicing.pdf import generate_invoice_pdf
from server_store.services import invoices
from server_store.services.errors import NotFoundError
from server_store.web.deps import get_db
from server_store.web.templating import templates

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.get("")
def list_invoices(request: Request, db: Session = Depends(get_db)):
    rows = invoices.list_invoices(db)
    return templates.TemplateResponse(request, "invoices/list.html", {"invoices": rows})


@router.get("/{invoice_id}")
def show_invoice(request: Request, invoice_id: int, db: Session = Depends(get_db)):
    invoice = invoices.get_invoice(db, invoice_id)
    return templates.TemplateResponse(request, "invoices/detail.html", {"invoice": invoice})


@router.post("/{invoice_id}/generate")
def generate(invoice_id: int, db: Session = Depends(get_db)):
    generate_invoice_pdf(db, invoice_id)
    return RedirectResponse(f"/invoices/{invoice_id}", status_code=303)


@router.get("/{invoice_id}/pdf")
def download(invoice_id: int, db: Session = Depends(get_db)):
    invoice = invoices.get_invoice(db, invoice_id)
    if not invoice.pdf_path:
        raise NotFoundError("PDF has not been generated yet")
    return FileResponse(invoice.pdf_path, filename=f"{invoice.internal_number}.pdf", media_type="application/pdf")
