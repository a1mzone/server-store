from decimal import Decimal

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from server_store.services import configs, machines, parts
from server_store.services.ram_planner import plan_ram
from server_store.web.deps import get_db
from server_store.web.templating import templates

router = APIRouter(prefix="/configs", tags=["configs"])


@router.get("")
def list_configs(request: Request, db: Session = Depends(get_db)):
    rows = configs.list_configs(db)
    return templates.TemplateResponse(request, "configs/list.html", {"configs": rows})


@router.get("/new")
def new_config_form(request: Request, db: Session = Depends(get_db)):
    all_machines = machines.list_machines(db)
    return templates.TemplateResponse(request, "configs/new.html", {"machines": all_machines})


@router.post("/new")
def create_config(
    request: Request,
    name: str = Form(...),
    machine_id: int = Form(...),
    description: str = Form(""),
    sale_price: str = Form(""),
    db: Session = Depends(get_db),
):
    config = configs.create_config(
        db,
        name=name,
        machine_id=machine_id,
        description=description or None,
        sale_price=Decimal(sale_price) if sale_price else None,
    )
    return RedirectResponse(f"/configs/{config.id}", status_code=303)


@router.get("/{config_id}")
def show_config(request: Request, config_id: int, ram_target_gb: int | None = None, db: Session = Depends(get_db)):
    config = configs.get_config(db, config_id)
    all_parts = parts.list_parts(db)

    ram_plans = None
    if ram_target_gb is not None and config.machine.ram_slots:
        ram_plans = plan_ram(ram_target_gb, config.machine.ram_slots)

    return templates.TemplateResponse(
        request,
        "configs/detail.html",
        {"config": config, "parts": all_parts, "ram_target_gb": ram_target_gb, "ram_plans": ram_plans},
    )


@router.post("/{config_id}/allocate")
def allocate(
    config_id: int,
    part_id: int = Form(...),
    quantity: int = Form(1),
    db: Session = Depends(get_db),
):
    configs.allocate_part(db, config_id=config_id, part_id=part_id, quantity=quantity)
    return RedirectResponse(f"/configs/{config_id}", status_code=303)


@router.post("/{config_id}/deallocate")
def deallocate(
    config_id: int,
    part_id: int = Form(...),
    quantity: int = Form(1),
    db: Session = Depends(get_db),
):
    configs.deallocate_part(db, config_id=config_id, part_id=part_id, quantity=quantity)
    return RedirectResponse(f"/configs/{config_id}", status_code=303)


@router.post("/{config_id}/available")
def mark_available(config_id: int, db: Session = Depends(get_db)):
    configs.mark_available(db, config_id)
    return RedirectResponse(f"/configs/{config_id}", status_code=303)
