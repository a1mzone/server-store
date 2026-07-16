import re
from difflib import SequenceMatcher

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from server_store.models import Part
from server_store.services.errors import NotFoundError

SIMILARITY_THRESHOLD = 0.72


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def derive_model_label(
    category: str,
    *,
    capacity_gb: int | None = None,
    speed_mhz: int | None = None,
    module_type: str | None = None,
    module_form: str | None = None,
    ecc: bool | None = None,
    interface: str | None = None,
    cores: int | None = None,
    threads: int | None = None,
) -> str | None:
    """Build a canonical model string from structured spec fields, so the
    same spec always produces the same label regardless of how someone types it."""
    if category == "ram" and capacity_gb:
        bits = [f"{capacity_gb}GB"]
        if module_type:
            bits.append(module_type.upper())
        if module_form:
            bits.append(module_form.upper())
        if speed_mhz:
            bits.append(f"{speed_mhz}MHz")
        if ecc:
            bits.append("ECC")
        return " ".join(bits)

    if category == "disk" and capacity_gb:
        bits = [f"{capacity_gb}GB"]
        if interface:
            bits.append(interface)
        return " ".join(bits)

    return None


def find_exact_part(session: Session, *, category: str, manufacturer: str, model: str) -> Part | None:
    manufacturer = _normalize(manufacturer)
    model = _normalize(model)
    stmt = select(Part).where(
        Part.category == category,
        func.lower(Part.manufacturer) == manufacturer.lower(),
        func.lower(Part.model) == model.lower(),
    )
    return session.scalars(stmt).first()


def find_similar_parts(
    session: Session, *, category: str, manufacturer: str, model: str, threshold: float = SIMILARITY_THRESHOLD
) -> list[Part]:
    """Fuzzy-match against existing parts in the same category, to catch
    likely typos/duplicates before creating a new catalog entry."""
    key = f"{_normalize(manufacturer)} {_normalize(model)}".lower()
    candidates = session.scalars(select(Part).where(Part.category == category)).all()

    scored: list[tuple[float, Part]] = []
    for p in candidates:
        ratio = SequenceMatcher(None, key, f"{p.manufacturer} {p.model}".lower()).ratio()
        if ratio >= threshold:
            scored.append((ratio, p))
    scored.sort(key=lambda t: -t[0])
    return [p for _, p in scored]


def search_parts(session: Session, query: str) -> list[Part]:
    like = f"%{query.strip()}%"
    stmt = select(Part).where(
        (Part.manufacturer.ilike(like)) | (Part.model.ilike(like)) | (Part.category.ilike(like))
    ).order_by(Part.category, Part.manufacturer, Part.model)
    return list(session.scalars(stmt))


def get_or_create_part(
    session: Session,
    *,
    category: str,
    manufacturer: str,
    model: str | None = None,
    spec_notes: str | None = None,
    capacity_gb: int | None = None,
    speed_mhz: int | None = None,
    module_type: str | None = None,
    module_form: str | None = None,
    ecc: bool | None = None,
    interface: str | None = None,
    cores: int | None = None,
    threads: int | None = None,
) -> Part:
    manufacturer = _normalize(manufacturer)
    if model is not None:
        model = _normalize(model)
    else:
        model = derive_model_label(
            category,
            capacity_gb=capacity_gb,
            speed_mhz=speed_mhz,
            module_type=module_type,
            module_form=module_form,
            ecc=ecc,
            interface=interface,
            cores=cores,
            threads=threads,
        )
        if model is None:
            raise ValueError(
                f"model is required for category '{category}' (or pass structured spec fields, "
                "e.g. capacity_gb/speed_mhz for ram)"
            )

    existing = find_exact_part(session, category=category, manufacturer=manufacturer, model=model)
    if existing is not None:
        return existing

    part = Part(
        category=category,
        manufacturer=manufacturer,
        model=model,
        spec_notes=spec_notes,
        capacity_gb=capacity_gb,
        speed_mhz=speed_mhz,
        module_type=module_type.upper() if module_type else None,
        module_form=module_form.upper() if module_form else None,
        ecc=ecc,
        interface=interface or None,
        cores=cores,
        threads=threads,
    )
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


def distinct_manufacturers(session: Session) -> list[str]:
    stmt = select(Part.manufacturer).distinct().order_by(Part.manufacturer)
    return list(session.scalars(stmt))


def distinct_models(session: Session, *, category: str | None = None) -> list[str]:
    stmt = select(Part.model).distinct().order_by(Part.model)
    if category is not None:
        stmt = stmt.where(Part.category == category)
    return list(session.scalars(stmt))
