import json
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from server_store.seed_suggestions import (
    KNOWN_BAY_SIZES,
    KNOWN_DISK_CAPACITIES_GB,
    KNOWN_DISK_MANUFACTURERS,
    KNOWN_MACHINE_MANUFACTURERS,
    KNOWN_MACHINE_SOURCES,
    KNOWN_RAM_CAPACITIES_GB,
    KNOWN_RAM_MANUFACTURERS,
    KNOWN_RAM_SPEEDS_MHZ,
    KNOWN_SERVER_ACCESSORIES,
    KNOWN_SERVER_MODELS,
    KNOWN_SERVER_SPECS,
)
from server_store.services import machines
from server_store.services.receiving import DiskLine, ExtraLine, RamLine, receive_machine
from server_store.web.deps import get_db
from server_store.web.templating import templates

router = APIRouter(prefix="/machines", tags=["machines"])


def _machine_suggestions(db: Session) -> dict:
    manufacturers = sorted(set(KNOWN_MACHINE_MANUFACTURERS) | set(machines.distinct_manufacturers(db)))
    models = sorted(set(m for _, m in KNOWN_SERVER_MODELS) | set(machines.distinct_models(db)))
    sources = sorted(set(KNOWN_MACHINE_SOURCES) | set(machines.distinct_sources(db)))
    known_specs_json = json.dumps({f"{m}|||{mo}".lower(): spec for (m, mo), spec in KNOWN_SERVER_SPECS.items()})
    return {
        "manufacturer_suggestions": manufacturers,
        "model_suggestions": models,
        "source_suggestions": sources,
        "bay_size_suggestions": KNOWN_BAY_SIZES,
        "known_specs_json": known_specs_json,
        "ram_manufacturer_suggestions": sorted(set(KNOWN_RAM_MANUFACTURERS)),
        "disk_manufacturer_suggestions": sorted(set(KNOWN_DISK_MANUFACTURERS)),
        "ram_capacity_suggestions": KNOWN_RAM_CAPACITIES_GB,
        "disk_capacity_suggestions": KNOWN_DISK_CAPACITIES_GB,
        "ram_speeds_json": json.dumps(KNOWN_RAM_SPEEDS_MHZ),
    }


@router.get("")
def list_machines(request: Request, db: Session = Depends(get_db)):
    rows = machines.list_machines(db)
    return templates.TemplateResponse(request, "machines/list.html", {"machines": rows})


@router.get("/new")
def new_machine_form(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(request, "machines/new.html", _machine_suggestions(db))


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


@router.get("/receive")
def receive_machine_form(request: Request, db: Session = Depends(get_db)):
    known_accessories_json = json.dumps(
        {f"{m}|||{mo}".lower(): acc for (m, mo), acc in KNOWN_SERVER_ACCESSORIES.items()}
    )
    return templates.TemplateResponse(
        request,
        "machines/receive.html",
        {**_machine_suggestions(db), "known_accessories_json": known_accessories_json},
    )


@router.post("/receive")
async def receive_machine_submit(request: Request, db: Session = Depends(get_db)):
    form = await request.form()

    def zipped(*names: str) -> list[tuple[str, ...]]:
        columns = [form.getlist(name) for name in names]
        return list(zip(*columns))

    ram_lines = []
    for qty, capacity, speed, module_type, module_form, ecc, manufacturer in zipped(
        "ram_qty", "ram_capacity_gb", "ram_speed_mhz", "ram_module_type", "ram_module_form", "ram_ecc", "ram_manufacturer"
    ):
        if not qty or not capacity:
            continue
        ram_lines.append(
            RamLine(
                quantity=int(qty),
                capacity_gb=int(capacity),
                speed_mhz=int(speed) if speed else None,
                module_type=module_type or None,
                module_form=module_form or "RDIMM",
                ecc=ecc == "true",
                manufacturer=manufacturer.strip() or "Unknown",
            )
        )

    disk_lines = []
    for qty, capacity, interface, media_type, rpm, manufacturer in zipped(
        "disk_qty", "disk_capacity_gb", "disk_interface", "disk_media_type", "disk_rpm", "disk_manufacturer"
    ):
        if not qty or not capacity:
            continue
        disk_lines.append(
            DiskLine(
                quantity=int(qty),
                capacity_gb=int(capacity),
                interface=interface or None,
                media_type=media_type or None,
                rpm=int(rpm) if rpm else None,
                manufacturer=manufacturer.strip() or "Unknown",
            )
        )

    extra_lines = []
    for category, manufacturer, model, qty in zipped(
        "extra_category", "extra_manufacturer", "extra_model", "extra_qty"
    ):
        if not manufacturer.strip() or not model.strip():
            continue
        extra_lines.append(
            ExtraLine(category=category or "other", manufacturer=manufacturer.strip(), model=model.strip(), quantity=int(qty) if qty else 1)
        )

    cpu_manufacturer = str(form.get("cpu_manufacturer", "")).strip()
    cpu_model = str(form.get("cpu_model", "")).strip()
    cpu_qty = str(form.get("cpu_qty", "")).strip()
    cpu_sockets_raw = str(form.get("cpu_sockets", "")).strip()
    cpu_line = (
        ExtraLine(
            category="cpu",
            manufacturer=cpu_manufacturer,
            model=cpu_model,
            quantity=int(cpu_qty) if cpu_qty else (int(cpu_sockets_raw) if cpu_sockets_raw else 1),
        )
        if cpu_manufacturer and cpu_model
        else None
    )

    nic_manufacturer = str(form.get("nic_manufacturer", "")).strip()
    nic_model = str(form.get("nic_model", "")).strip()
    nic_line = ExtraLine(category="nic", manufacturer=nic_manufacturer, model=nic_model) if nic_manufacturer and nic_model else None

    raid_manufacturer = str(form.get("raid_manufacturer", "")).strip()
    raid_model = str(form.get("raid_model", "")).strip()
    raid_line = (
        ExtraLine(category="raid_card", manufacturer=raid_manufacturer, model=raid_model)
        if raid_manufacturer and raid_model
        else None
    )

    def opt(name: str) -> str | None:
        value = str(form.get(name, "")).strip()
        return value or None

    manufacturer = str(form.get("manufacturer", "")).strip()
    model = str(form.get("model", "")).strip()
    cpu_sockets = opt("cpu_sockets")
    ram_slots = opt("ram_slots")
    purchase_price = opt("purchase_price")
    purchase_date = opt("purchase_date")
    sale_price = opt("sale_price")

    machine, config = receive_machine(
        db,
        machine_kwargs=dict(
            manufacturer=manufacturer,
            model=model,
            form_factor=opt("form_factor"),
            cpu_sockets=int(cpu_sockets) if cpu_sockets else None,
            ram_slots=int(ram_slots) if ram_slots else None,
            drive_bays=int(opt("drive_bays")) if opt("drive_bays") else None,
            bay_size=opt("bay_size"),
            psu_count=int(opt("psu_count")) if opt("psu_count") else None,
            psu_watts=int(opt("psu_watts")) if opt("psu_watts") else None,
            condition=opt("condition"),
            purchase_price=Decimal(purchase_price) if purchase_price else None,
            purchase_date=date.fromisoformat(purchase_date) if purchase_date else None,
            source=opt("source"),
        ),
        config_name=opt("config_name") or f"{manufacturer} {model} - as received",
        sale_price=Decimal(sale_price) if sale_price else None,
        cpu=cpu_line,
        ram_lines=ram_lines,
        disk_lines=disk_lines,
        nic=nic_line,
        raid_card=raid_line,
        extras=extra_lines,
    )
    return RedirectResponse(f"/configs/{config.id}", status_code=303)


@router.get("/{machine_id}")
def show_machine(request: Request, machine_id: int, db: Session = Depends(get_db)):
    machine = machines.get_machine(db, machine_id)
    return templates.TemplateResponse(request, "machines/detail.html", {"machine": machine})


@router.get("/{machine_id}/edit")
def edit_machine_form(request: Request, machine_id: int, db: Session = Depends(get_db)):
    machine = machines.get_machine(db, machine_id)
    return templates.TemplateResponse(
        request, "machines/edit.html", {"machine": machine, **_machine_suggestions(db)}
    )


@router.post("/{machine_id}/edit")
def edit_machine_submit(
    request: Request,
    machine_id: int,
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
    machines.update_machine(
        db,
        machine_id,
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
    return RedirectResponse(f"/machines/{machine_id}", status_code=303)
