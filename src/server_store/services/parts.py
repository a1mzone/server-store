from sqlalchemy import select
from sqlalchemy.orm import Session

from server_store.models import Part
from server_store.services.errors import NotFoundError


def get_or_create_part(
    session: Session,
    *,
    category: str,
    manufacturer: str,
    model: str,
    spec_notes: str | None = None,
) -> Part:
    stmt = select(Part).where(
        Part.category == category,
        Part.manufacturer == manufacturer,
        Part.model == model,
    )
    part = session.scalars(stmt).first()
    if part is not None:
        return part

    part = Part(category=category, manufacturer=manufacturer, model=model, spec_notes=spec_notes)
    session.add(part)
    session.commit()
    session.refresh(part)
    return part


def get_part(session: Session, part_id: int) -> Part:
    part = session.get(Part, part_id)
    if part is None:
        raise NotFoundError(f"part {part_id} not found")
    return part


def list_parts(session: Session, *, category: str | None = None) -> list[Part]:
    stmt = select(Part).order_by(Part.category, Part.manufacturer, Part.model)
    if category is not None:
        stmt = stmt.where(Part.category == category)
    return list(session.scalars(stmt))
