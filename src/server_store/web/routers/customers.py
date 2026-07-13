from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from server_store.services import customers
from server_store.web.deps import get_db
from server_store.web.templating import templates

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("")
def list_customers(request: Request, db: Session = Depends(get_db)):
    rows = customers.list_customers(db)
    return templates.TemplateResponse(request, "customers/list.html", {"customers": rows})


@router.get("/new")
def new_customer_form(request: Request):
    return templates.TemplateResponse(request, "customers/new.html", {})


@router.post("/new")
def create_customer(
    request: Request,
    name: str = Form(...),
    email: str = Form(""),
    phone: str = Form(""),
    company: str = Form(""),
    address: str = Form(""),
    bobshop_username: str = Form(""),
    notes: str = Form(""),
    db: Session = Depends(get_db),
):
    customers.add_customer(
        db,
        name=name,
        email=email or None,
        phone=phone or None,
        company=company or None,
        address=address or None,
        bobshop_username=bobshop_username or None,
        notes=notes or None,
    )
    return RedirectResponse("/customers", status_code=303)
