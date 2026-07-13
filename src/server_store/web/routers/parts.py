from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from server_store.services import parts
from server_store.web.deps import get_db
from server_store.web.templating import templates

router = APIRouter(prefix="/parts", tags=["parts"])


@router.get("")
def list_parts(request: Request, db: Session = Depends(get_db)):
    rows = parts.list_parts(db)
    return templates.TemplateResponse(request, "parts/list.html", {"parts": rows})


@router.get("/new")
def new_part_form(request: Request):
    return templates.TemplateResponse(request, "parts/new.html", {})


@router.post("/new")
def create_part(
    request: Request,
    category: str = Form(...),
    manufacturer: str = Form(...),
    model: str = Form(...),
    spec_notes: str = Form(""),
    db: Session = Depends(get_db),
):
    parts.get_or_create_part(
        db, category=category, manufacturer=manufacturer, model=model, spec_notes=spec_notes or None
    )
    return RedirectResponse("/parts", status_code=303)
