import json

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from server_store.seed_suggestions import (
    KNOWN_CPU_MODELS,
    KNOWN_DISK_CAPACITIES_GB,
    KNOWN_DISK_MANUFACTURERS,
    KNOWN_PART_MANUFACTURERS,
    KNOWN_RAM_CAPACITIES_GB,
    KNOWN_RAM_MANUFACTURERS,
    KNOWN_RAM_SPEEDS_MHZ,
    all_known_accessory_models,
)
from server_store.services import parts
from server_store.web.deps import get_db
from server_store.web.templating import templates

router = APIRouter(prefix="/parts", tags=["parts"])


def _suggestions(db: Session) -> dict:
    manufacturers = sorted(set(KNOWN_PART_MANUFACTURERS) | set(parts.distinct_manufacturers(db)))

    known_accessories = all_known_accessory_models()
    known_models = {m for _, m in KNOWN_CPU_MODELS} | set(known_accessories["nic"]) | set(known_accessories["raid_card"])
    models = sorted(known_models | set(parts.distinct_models(db)))

    return {
        "manufacturer_suggestions": manufacturers,
        "model_suggestions": models,
        "ram_manufacturer_suggestions": sorted(set(KNOWN_RAM_MANUFACTURERS)),
        "disk_manufacturer_suggestions": sorted(set(KNOWN_DISK_MANUFACTURERS)),
        "ram_capacity_suggestions": KNOWN_RAM_CAPACITIES_GB,
        "disk_capacity_suggestions": KNOWN_DISK_CAPACITIES_GB,
        "ram_speeds_json": json.dumps(KNOWN_RAM_SPEEDS_MHZ),
    }


@router.get("")
def list_parts(request: Request, db: Session = Depends(get_db)):
    rows = parts.list_parts(db)
    return templates.TemplateResponse(request, "parts/list.html", {"parts": rows})


@router.get("/find")
def find_parts(request: Request, q: str = "", db: Session = Depends(get_db)):
    rows = parts.search_parts(db, q) if q else []
    return templates.TemplateResponse(request, "parts/find.html", {"query": q, "results": rows})


@router.get("/new")
def new_part_form(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(request, "parts/new.html", _suggestions(db))


@router.post("/new")
def create_part(
    request: Request,
    category: str = Form(...),
    manufacturer: str = Form(...),
    model: str = Form(""),
    capacity_gb: str = Form(""),
    speed_mhz: str = Form(""),
    module_type: str = Form(""),
    module_form: str = Form(""),
    ecc: bool = Form(False),
    interface: str = Form(""),
    media_type: str = Form(""),
    rpm: str = Form(""),
    cores: str = Form(""),
    threads: str = Form(""),
    spec_notes: str = Form(""),
    confirm: bool = Form(False),
    db: Session = Depends(get_db),
):
    capacity_gb_i = int(capacity_gb) if capacity_gb else None
    speed_mhz_i = int(speed_mhz) if speed_mhz else None
    cores_i = int(cores) if cores else None
    threads_i = int(threads) if threads else None

    # Server RAM is assumed RDIMM/ECC; the web form pre-checks/pre-selects
    # these for category=ram via JS, so a submitted "false"/blank here for
    # ram would be an explicit user choice, not just an unset default.
    module_form_value = module_form or ("RDIMM" if category == "ram" else None)

    media_type_value = media_type or None
    rpm_value = int(rpm) if rpm else None
    if category == "disk" and capacity_gb_i and media_type_value is None:
        defaults = parts.infer_disk_defaults(capacity_gb_i)
        media_type_value = defaults["media_type"]
        rpm_value = rpm_value if rpm_value is not None else defaults["rpm"]

    resolved_model = model.strip() or parts.derive_model_label(
        category,
        capacity_gb=capacity_gb_i,
        speed_mhz=speed_mhz_i,
        module_type=module_type or None,
        module_form=module_form_value,
        ecc=ecc,
        interface=interface or None,
        media_type=media_type_value,
        rpm=rpm_value,
        cores=cores_i,
        threads=threads_i,
    )

    form_state = {
        "category": category,
        "manufacturer": manufacturer,
        "model": model,
        "capacity_gb": capacity_gb,
        "speed_mhz": speed_mhz,
        "module_type": module_type,
        "module_form": module_form,
        "ecc": ecc,
        "interface": interface,
        "media_type": media_type,
        "rpm": rpm,
        "cores": cores,
        "threads": threads,
        "spec_notes": spec_notes,
    }

    if resolved_model is None:
        return templates.TemplateResponse(
            request,
            "parts/new.html",
            {
                "error": "Enter a model, or fill in the structured spec fields for this category "
                "(e.g. capacity + speed for ram).",
                "form": form_state,
                **_suggestions(db),
            },
            status_code=400,
        )

    exact = parts.find_exact_part(db, category=category, manufacturer=manufacturer, model=resolved_model)
    if exact is not None:
        return RedirectResponse("/parts", status_code=303)

    if not confirm:
        similar = parts.find_similar_parts(db, category=category, manufacturer=manufacturer, model=resolved_model)
        if similar:
            return templates.TemplateResponse(
                request,
                "parts/new.html",
                {"similar": similar, "form": form_state, **_suggestions(db)},
                status_code=400,
            )

    parts.get_or_create_part(
        db,
        category=category,
        manufacturer=manufacturer,
        model=resolved_model,
        spec_notes=spec_notes or None,
        capacity_gb=capacity_gb_i,
        speed_mhz=speed_mhz_i,
        module_type=module_type or None,
        module_form=module_form_value,
        ecc=ecc,
        interface=interface or None,
        media_type=media_type_value,
        rpm=rpm_value,
        cores=cores_i,
        threads=threads_i,
    )
    return RedirectResponse("/parts", status_code=303)
