import json
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from server_store.seed_suggestions import (
    KNOWN_BAY_SIZES,
    KNOWN_MACHINE_MANUFACTURERS,
    KNOWN_MACHINE_SOURCES,
    KNOWN_SERVER_MODELS,
    KNOWN_SERVER_SPECS,
)
from server_store.services import machines
from server_store.web.deps import get_db
from server_store.web.templating import templates

router = APIRouter(prefix="/machines", tags=["machines"])


@router.get("")
def list_machines(request: Request, db: Session = Depends(get_db)):
    rows = machines.list_machines(db)
    return templates.TemplateResponse(request, "machines/list.html", {"machines": rows})


@router.get("/new")
def new_machine_form(request: Request, db: Session = Depends(get_db)):
    manufacturers = sorted(set(KNOWN_MACHINE_MANUFACTURERS) | set(machines.distinct_manufacturers(db)))
    models = sorted(set(m for _, m in KNOWN_SERVER_MODELS) | set(machines.distinct_models(db)))
    sources = sorted(set(KNOWN_MACHINE_SOURCES) | set(machines.distinct_sources(db)))
    known_specs_json = json.dumps({f"{m}|||{mo}".lower(): spec for (m, mo), spec in KNOWN_SERVER_SPECS.items()})
    return templates.TemplateResponse(
        request,
        "machines/new.html",
        {
            "manufacturer_suggestions": manufacturers,
            "model_suggestions": models,
            "source_suggestions": sources,
            "bay_size_suggestions": KNOWN_BAY_SIZES,
            "known_specs_json": known_specs_json,
        },
    )


@router.post("/new")
def create_machine(
    request: Request,
    manufacturer: str = Form(...),
    model: str = Form(...),
    form_factor: str = Form(""),
    cpu_sockets: str = Form(""),
    ram_slots: str = Form(""),
    drive_bays: str = Form(""),
    bay_size: str = Form(""),
    psu: str = Form(""),
    psu_count: str = Form(""),
    psu_watts: str = Form(""),
    serial_number: str = Form(""),
    condition: str = Form(""),
    purchase_price: str = Form(""),
    purchase_date: str = Form(""),
    source: str = Form(""),
    spec_notes: str = Form(""),
    db: Session = Depends(get_db),
):
    machine = machines.add_machine(
        db,
        manufacturer=manufacturer,
        model=model,
        form_factor=form_factor or None,
        cpu_sockets=int(cpu_sockets) if cpu_sockets else None,
        ram_slots=int(ram_slots) if ram_slots else None,
        drive_bays=int(drive_bays) if drive_bays else None,
        bay_size=bay_size or None,
        psu=psu or None,
        psu_count=int(psu_count) if psu_count else None,
        psu_watts=int(psu_watts) if psu_watts else None,
        spec_notes=spec_notes or None,
        serial_number=serial_number or None,
        condition=condition or None,
        purchase_price=Decimal(purchase_price) if purchase_price else None,
        purchase_date=date.fromisoformat(purchase_date) if purchase_date else None,
        source=source or None,
    )
    return RedirectResponse(f"/machines/{machine.id}", status_code=303)


@router.get("/{machine_id}")
def show_machine(request: Request, machine_id: int, db: Session = Depends(get_db)):
    machine = machines.get_machine(db, machine_id)
    return templates.TemplateResponse(request, "machines/detail.html", {"machine": machine})
