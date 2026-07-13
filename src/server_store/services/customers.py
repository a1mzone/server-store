from sqlalchemy import select
from sqlalchemy.orm import Session

from server_store.models import Customer
from server_store.services.errors import NotFoundError


def add_customer(
    session: Session,
    *,
    name: str,
    email: str | None = None,
    phone: str | None = None,
    company: str | None = None,
    address: str | None = None,
    bobshop_username: str | None = None,
    notes: str | None = None,
) -> Customer:
    customer = Customer(
        name=name,
        email=email,
        phone=phone,
        company=company,
        address=address,
        bobshop_username=bobshop_username,
        notes=notes,
    )
    session.add(customer)
    session.commit()
    session.refresh(customer)
    return customer


def get_customer(session: Session, customer_id: int) -> Customer:
    customer = session.get(Customer, customer_id)
    if customer is None:
        raise NotFoundError(f"customer {customer_id} not found")
    return customer


def list_customers(session: Session) -> list[Customer]:
    return list(session.scalars(select(Customer).order_by(Customer.name)))
