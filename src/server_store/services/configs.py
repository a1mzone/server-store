from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from server_store.models import Config, ConfigPart, ConfigStatus, Machine, MachineStatus
from server_store.services import inventory
from server_store.services.errors import InvalidStateError, NotFoundError


def create_config(
    session: Session,
    *,
    name: str,
    machine_id: int,
    description: str | None = None,
    sale_price: Decimal | None = None,
) -> Config:
    machine = session.get(Machine, machine_id)
    if machine is None:
        raise NotFoundError(f"machine {machine_id} not found")
    if machine.status == MachineStatus.SOLD:
        raise InvalidStateError(f"machine {machine_id} has already been sold")

    config = Config(
        name=name,
        machine_id=machine_id,
        description=description,
        sale_price=sale_price,
        status=ConfigStatus.DRAFT,
    )
    session.add(config)
    session.commit()
    session.refresh(config)
    return config


def get_config(session: Session, config_id: int) -> Config:
    config = session.get(Config, config_id)
    if config is None:
        raise NotFoundError(f"config {config_id} not found")
    return config


def list_configs(session: Session, *, status: ConfigStatus | None = None) -> list[Config]:
    stmt = select(Config).order_by(Config.id)
    if status is not None:
        stmt = stmt.where(Config.status == status)
    return list(session.scalars(stmt))


def allocate_part(session: Session, *, config_id: int, part_id: int, quantity: int) -> ConfigPart:
    """Pull `quantity` of a part out of spare-parts inventory and attach it to a config."""
    config = get_config(session, config_id)
    if config.status == ConfigStatus.SOLD:
        raise InvalidStateError(f"config {config_id} is already sold")

    inventory.consume_stock(session, part_id, quantity)

    existing = session.scalars(
        select(ConfigPart).where(ConfigPart.config_id == config_id, ConfigPart.part_id == part_id)
    ).first()
    if existing is not None:
        existing.quantity += quantity
    else:
        existing = ConfigPart(config_id=config_id, part_id=part_id, quantity=quantity)
        session.add(existing)

    if config.machine.status == MachineStatus.IN_STOCK:
        config.machine.status = MachineStatus.BUILDING

    session.commit()
    session.refresh(existing)
    return existing


def deallocate_part(session: Session, *, config_id: int, part_id: int, quantity: int) -> None:
    """Undo an allocation: return parts to spare-parts inventory."""
    config = get_config(session, config_id)
    if config.status == ConfigStatus.SOLD:
        raise InvalidStateError(f"config {config_id} is already sold, cannot modify")

    config_part = session.scalars(
        select(ConfigPart).where(ConfigPart.config_id == config_id, ConfigPart.part_id == part_id)
    ).first()
    if config_part is None or config_part.quantity < quantity:
        have = config_part.quantity if config_part else 0
        raise InvalidStateError(f"config {config_id} only has {have} of part {part_id} allocated")

    config_part.quantity -= quantity
    if config_part.quantity == 0:
        session.delete(config_part)

    inventory.restock(session, part_id, quantity)
    session.commit()


def mark_available(session: Session, config_id: int) -> Config:
    config = get_config(session, config_id)
    if config.status != ConfigStatus.DRAFT:
        raise InvalidStateError(f"config {config_id} is not in draft status")
    config.status = ConfigStatus.AVAILABLE
    session.commit()
    session.refresh(config)
    return config
