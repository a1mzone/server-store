from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from server_store.models import InventoryItem, Part
from server_store.services.errors import InsufficientStockError, NotFoundError


def add_stock(
    session: Session,
    *,
    part_id: int,
    quantity: int,
    unit_cost: Decimal | None = None,
    condition: str | None = None,
    location: str | None = None,
    acquired_date: date | None = None,
    notes: str | None = None,
) -> InventoryItem:
    if session.get(Part, part_id) is None:
        raise NotFoundError(f"part {part_id} not found")
    if quantity <= 0:
        raise ValueError("quantity must be positive")

    item = InventoryItem(
        part_id=part_id,
        quantity_on_hand=quantity,
        unit_cost=unit_cost,
        condition=condition,
        location=location,
        acquired_date=acquired_date,
        notes=notes,
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


def stock_level(session: Session, part_id: int) -> int:
    stmt = select(func.coalesce(func.sum(InventoryItem.quantity_on_hand), 0)).where(
        InventoryItem.part_id == part_id
    )
    return int(session.scalar(stmt) or 0)


def consume_stock(session: Session, part_id: int, quantity: int) -> None:
    """Decrement quantity_on_hand across stock lots (oldest first) for a part."""
    if quantity <= 0:
        raise ValueError("quantity must be positive")

    available = stock_level(session, part_id)
    if available < quantity:
        raise InsufficientStockError(
            f"not enough stock for part {part_id}: requested {quantity}, available {available}"
        )

    remaining = quantity
    stmt = (
        select(InventoryItem)
        .where(InventoryItem.part_id == part_id, InventoryItem.quantity_on_hand > 0)
        .order_by(InventoryItem.acquired_date.asc().nulls_last(), InventoryItem.id.asc())
        .with_for_update()
    )
    for lot in session.scalars(stmt):
        if remaining <= 0:
            break
        take = min(lot.quantity_on_hand, remaining)
        lot.quantity_on_hand -= take
        remaining -= take

    session.commit()


def restock(session: Session, part_id: int, quantity: int) -> None:
    """Return quantity to inventory (e.g. a config was unwound). Adds a new lot."""
    add_stock(session, part_id=part_id, quantity=quantity, notes="returned to stock")


def list_inventory(session: Session) -> list[InventoryItem]:
    stmt = select(InventoryItem).order_by(InventoryItem.part_id, InventoryItem.id)
    return list(session.scalars(stmt))
