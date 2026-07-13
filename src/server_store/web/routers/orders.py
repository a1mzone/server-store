from decimal import Decimal

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from server_store.models import ConfigStatus
from server_store.services import configs, customers, orders
from server_store.web.deps import get_db
from server_store.web.templating import templates

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("")
def list_orders(request: Request, db: Session = Depends(get_db)):
    rows = orders.list_orders(db)
    return templates.TemplateResponse(request, "orders/list.html", {"orders": rows})


@router.get("/new")
def new_order_form(request: Request, db: Session = Depends(get_db)):
    available_configs = configs.list_configs(db, status=ConfigStatus.AVAILABLE)
    all_customers = customers.list_customers(db)
    return templates.TemplateResponse(
        request, "orders/new.html", {"configs": available_configs, "customers": all_customers}
    )


@router.post("/new")
def sell_config(
    request: Request,
    config_id: int = Form(...),
    customer_id: int = Form(...),
    unit_price: str = Form(""),
    external_ref: str = Form(""),
    due_in_days: int = Form(14),
    db: Session = Depends(get_db),
):
    order, _invoice = orders.sell_config(
        db,
        config_id=config_id,
        customer_id=customer_id,
        unit_price=Decimal(unit_price) if unit_price else None,
        external_ref=external_ref or None,
        due_in_days=due_in_days,
    )
    return RedirectResponse(f"/orders/{order.id}", status_code=303)


@router.get("/{order_id}")
def show_order(request: Request, order_id: int, db: Session = Depends(get_db)):
    order = orders.get_order(db, order_id)
    return templates.TemplateResponse(request, "orders/detail.html", {"order": order})
