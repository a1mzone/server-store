import enum
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class MachineStatus(str, enum.Enum):
    IN_STOCK = "in_stock"
    BUILDING = "building"
    SOLD = "sold"


class ConfigStatus(str, enum.Enum):
    DRAFT = "draft"
    AVAILABLE = "available"
    SOLD = "sold"


class OrderStatus(str, enum.Enum):
    PENDING = "pending"
    PAID = "paid"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"


class InvoiceStatus(str, enum.Enum):
    DRAFT = "draft"
    ISSUED = "issued"
    PAID = "paid"


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(50))
    company: Mapped[str | None] = mapped_column(String(200))
    address: Mapped[str | None] = mapped_column(Text)
    bobshop_username: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    orders: Mapped[list["Order"]] = relationship(back_populates="customer")


class Machine(Base):
    """A physical barebone/chassis unit purchased for refurbishment."""

    __tablename__ = "machines"

    id: Mapped[int] = mapped_column(primary_key=True)
    manufacturer: Mapped[str] = mapped_column(String(100))
    model: Mapped[str] = mapped_column(String(100))
    form_factor: Mapped[str | None] = mapped_column(String(50))
    cpu_sockets: Mapped[int | None] = mapped_column()
    ram_slots: Mapped[int | None] = mapped_column()
    drive_bays: Mapped[int | None] = mapped_column()
    bay_size: Mapped[str | None] = mapped_column(String(10))  # 2.5", 3.5", mixed - varies per unit, not per model
    psu: Mapped[str | None] = mapped_column(String(100))
    psu_count: Mapped[int | None] = mapped_column()  # 1, 2, 4 (redundancy)
    psu_watts: Mapped[int | None] = mapped_column()
    spec_notes: Mapped[str | None] = mapped_column(Text)
    serial_number: Mapped[str | None] = mapped_column(String(100), unique=True)
    condition: Mapped[str | None] = mapped_column(String(50))
    purchase_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    purchase_date: Mapped[date | None] = mapped_column(Date)
    source: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[MachineStatus] = mapped_column(
        Enum(MachineStatus, name="machine_status"), default=MachineStatus.IN_STOCK
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    configs: Mapped[list["Config"]] = relationship(back_populates="machine")
    history: Mapped[list["MachineHistory"]] = relationship(
        back_populates="machine", order_by="MachineHistory.changed_at.desc()"
    )


class MachineHistory(Base):
    """One row per changed field, recorded whenever a machine is edited."""

    __tablename__ = "machine_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id"))
    field: Mapped[str] = mapped_column(String(50))
    old_value: Mapped[str | None] = mapped_column(Text)
    new_value: Mapped[str | None] = mapped_column(Text)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    machine: Mapped["Machine"] = relationship(back_populates="history")


class Part(Base):
    """Catalog entry describing a kind of component (e.g. a specific CPU model)."""

    __tablename__ = "parts"

    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(50))  # cpu, ram, disk, psu, nic, gpu, raid_card, cable, other
    manufacturer: Mapped[str] = mapped_column(String(100))
    model: Mapped[str] = mapped_column(String(150))
    spec_notes: Mapped[str | None] = mapped_column(Text)

    # Structured spec fields, populated where the category calls for them.
    # ram: capacity_gb, speed_mhz, module_type, module_form, ecc
    # disk: capacity_gb, interface, media_type, rpm
    # cpu: cores, threads
    capacity_gb: Mapped[int | None] = mapped_column()
    speed_mhz: Mapped[int | None] = mapped_column()
    module_type: Mapped[str | None] = mapped_column(String(20))  # DDR3, DDR4, DDR5
    module_form: Mapped[str | None] = mapped_column(String(20))  # RDIMM, UDIMM, LRDIMM
    ecc: Mapped[bool | None] = mapped_column()
    interface: Mapped[str | None] = mapped_column(String(20))  # SATA, SAS, NVMe U.2, NVMe PCIe
    media_type: Mapped[str | None] = mapped_column(String(10))  # SSD, HDD
    rpm: Mapped[int | None] = mapped_column()  # HDD only: 7200, 10000, 15000
    cores: Mapped[int | None] = mapped_column()
    threads: Mapped[int | None] = mapped_column()

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("category", "manufacturer", "model", name="uq_part_identity"),)

    inventory_items: Mapped[list["InventoryItem"]] = relationship(back_populates="part")


class InventoryItem(Base):
    """A stock lot of a given part: quantity on hand, cost, and condition."""

    __tablename__ = "inventory_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    part_id: Mapped[int] = mapped_column(ForeignKey("parts.id"))
    quantity_on_hand: Mapped[int] = mapped_column(default=0)
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    condition: Mapped[str | None] = mapped_column(String(50))
    location: Mapped[str | None] = mapped_column(String(100))
    acquired_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    part: Mapped["Part"] = relationship(back_populates="inventory_items")


class Config(Base):
    """A specific sellable build: one machine chassis plus allocated parts."""

    __tablename__ = "configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    machine_id: Mapped[int] = mapped_column(ForeignKey("machines.id"))
    description: Mapped[str | None] = mapped_column(Text)
    sale_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    status: Mapped[ConfigStatus] = mapped_column(Enum(ConfigStatus, name="config_status"), default=ConfigStatus.DRAFT)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    machine: Mapped["Machine"] = relationship(back_populates="configs")
    parts: Mapped[list["ConfigPart"]] = relationship(back_populates="config", cascade="all, delete-orphan")
    order_lines: Mapped[list["OrderLine"]] = relationship(back_populates="config")


class ConfigPart(Base):
    """A part (and quantity) allocated out of inventory into a config."""

    __tablename__ = "config_parts"

    id: Mapped[int] = mapped_column(primary_key=True)
    config_id: Mapped[int] = mapped_column(ForeignKey("configs.id"))
    part_id: Mapped[int] = mapped_column(ForeignKey("parts.id"))
    quantity: Mapped[int] = mapped_column(default=1)

    config: Mapped["Config"] = relationship(back_populates="parts")
    part: Mapped["Part"] = relationship()


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    order_date: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    external_ref: Mapped[str | None] = mapped_column(String(100))  # e.g. Bobshop order id
    status: Mapped[OrderStatus] = mapped_column(Enum(OrderStatus, name="order_status"), default=OrderStatus.PENDING)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    customer: Mapped["Customer"] = relationship(back_populates="orders")
    lines: Mapped[list["OrderLine"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    invoice: Mapped["Invoice | None"] = relationship(back_populates="order", uselist=False)


class OrderLine(Base):
    __tablename__ = "order_lines"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    config_id: Mapped[int] = mapped_column(ForeignKey("configs.id"))
    quantity: Mapped[int] = mapped_column(default=1)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))

    order: Mapped["Order"] = relationship(back_populates="lines")
    config: Mapped["Config"] = relationship(back_populates="order_lines")

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity


class InvoiceCounter(Base):
    """Atomic per-year counter backing internal invoice numbering."""

    __tablename__ = "invoice_counters"

    year: Mapped[int] = mapped_column(primary_key=True)
    last_seq: Mapped[int] = mapped_column(default=0)


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), unique=True)
    internal_number: Mapped[str] = mapped_column(String(50), unique=True)
    external_number: Mapped[str | None] = mapped_column(String(100))  # e.g. Bobshop invoice/order id
    issue_date: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    due_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[InvoiceStatus] = mapped_column(
        Enum(InvoiceStatus, name="invoice_status"), default=InvoiceStatus.DRAFT
    )
    pdf_path: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    order: Mapped["Order"] = relationship(back_populates="invoice")
