from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from server_store.services import inventory, parts
from server_store.web.deps import get_db
from server_store.web.templating import templates

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.get("")
def list_inventory(request: Request, db: Session = Depends(get_db)):
    rows = inventory.list_inventory(db)
    return templates.TemplateResponse(request, "inventory/list.html", {"inventory": rows})


@router.get("/new")
def new_stock_form(request: Request, db: Session = Depends(get_db)):
    all_parts = parts.list_parts(db)
    return templates.TemplateResponse(request, "inventory/new.html", {"parts": all_parts})


@router.post("/new")
def add_stock(
    request: Request,
    part_id: int = Form(...),
    quantity: int = Form(...),
    unit_cost: str = Form(""),
    condition: str = Form(""),
    location: str = Form(""),
    acquired_date: str = Form(""),
    notes: str = Form(""),
    db: Session = Depends(get_db),
):
    inventory.add_stock(
        db,
        part_id=part_id,
        quantity=quantity,
        unit_cost=Decimal(unit_cost) if unit_cost else None,
        condition=condition or None,
        location=location or None,
        acquired_date=date.fromisoformat(acquired_date) if acquired_date else None,
        notes=notes or None,
    )
    return RedirectResponse("/inventory", status_code=303)
