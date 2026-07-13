from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from server_store.models import Config, ConfigStatus, Customer, Invoice, MachineStatus, Order, OrderLine
from server_store.services import invoices as invoices_service
from server_store.services.errors import InvalidStateError, NotFoundError


def sell_config(
    session: Session,
    *,
    config_id: int,
    customer_id: int,
    unit_price: Decimal | None = None,
    external_ref: str | None = None,
    due_in_days: int = 14,
) -> tuple[Order, Invoice]:
    """Sell a built config to a customer: creates the order + invoice and
    removes the config (and its machine) from sellable inventory."""
    config = session.get(Config, config_id)
    if config is None:
        raise NotFoundError(f"config {config_id} not found")
    if config.status == ConfigStatus.SOLD:
        raise InvalidStateError(f"config {config_id} is already sold")

    if session.get(Customer, customer_id) is None:
        raise NotFoundError(f"customer {customer_id} not found")

    price = unit_price if unit_price is not None else config.sale_price
    if price is None:
        raise InvalidStateError(f"config {config_id} has no sale price set; pass unit_price")

    order = Order(customer_id=customer_id, external_ref=external_ref)
    session.add(order)
    session.flush()

    line = OrderLine(order_id=order.id, config_id=config.id, quantity=1, unit_price=price)
    session.add(line)

    config.status = ConfigStatus.SOLD
    config.machine.status = MachineStatus.SOLD

    session.commit()
    session.refresh(order)

    invoice = invoices_service.create_invoice(
        session, order_id=order.id, external_number=external_ref, due_in_days=due_in_days
    )
    return order, invoice


def get_order(session: Session, order_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None:
        raise NotFoundError(f"order {order_id} not found")
    return order


def list_orders(session: Session) -> list[Order]:
    return list(session.scalars(select(Order).order_by(Order.id)))
