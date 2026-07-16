from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from server_store.models import Machine, MachineStatus
from server_store.services.errors import NotFoundError


def derive_psu_label(psu_count: int | None, psu_watts: int | None) -> str | None:
    if psu_count and psu_watts:
        return f"{psu_count} x {psu_watts}W"
    return None


def add_machine(
    session: Session,
    *,
    manufacturer: str,
    model: str,
    form_factor: str | None = None,
    cpu_sockets: int | None = None,
    ram_slots: int | None = None,
    drive_bays: int | None = None,
    bay_size: str | None = None,
    psu: str | None = None,
    psu_count: int | None = None,
    psu_watts: int | None = None,
    spec_notes: str | None = None,
    serial_number: str | None = None,
    condition: str | None = None,
    purchase_price: Decimal | None = None,
    purchase_date: date | None = None,
    source: str | None = None,
) -> Machine:
    machine = Machine(
        manufacturer=manufacturer,
        model=model,
        form_factor=form_factor,
        cpu_sockets=cpu_sockets,
        ram_slots=ram_slots,
        drive_bays=drive_bays,
        bay_size=bay_size,
        psu=psu or derive_psu_label(psu_count, psu_watts),
        psu_count=psu_count,
        psu_watts=psu_watts,
        spec_notes=spec_notes,
        serial_number=serial_number,
        condition=condition,
        purchase_price=purchase_price,
        purchase_date=purchase_date,
        source=source,
        status=MachineStatus.IN_STOCK,
    )
    session.add(machine)
    session.commit()
    session.refresh(machine)
    return machine


def get_machine(session: Session, machine_id: int) -> Machine:
    machine = session.get(Machine, machine_id)
    if machine is None:
        raise NotFoundError(f"machine {machine_id} not found")
    return machine


def list_machines(session: Session, *, status: MachineStatus | None = None) -> list[Machine]:
    stmt = select(Machine).order_by(Machine.id)
    if status is not None:
        stmt = stmt.where(Machine.status == status)
    return list(session.scalars(stmt))


def distinct_manufacturers(session: Session) -> list[str]:
    stmt = select(Machine.manufacturer).distinct().order_by(Machine.manufacturer)
    return list(session.scalars(stmt))


def distinct_models(session: Session) -> list[str]:
    stmt = select(Machine.model).distinct().order_by(Machine.model)
    return list(session.scalars(stmt))


def distinct_sources(session: Session) -> list[str]:
    stmt = select(Machine.source).distinct().where(Machine.source.is_not(None)).order_by(Machine.source)
    return list(session.scalars(stmt))
