from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.orm import Session

from server_store.models import Config, Machine
from server_store.services import configs, inventory, machines, parts


@dataclass
class RamLine:
    quantity: int
    capacity_gb: int
    speed_mhz: int | None = None
    module_type: str | None = None
    module_form: str = "RDIMM"
    ecc: bool = True
    manufacturer: str = "Unknown"


@dataclass
class DiskLine:
    quantity: int
    capacity_gb: int
    interface: str | None = None
    media_type: str | None = None
    rpm: int | None = None
    manufacturer: str = "Unknown"

    def __post_init__(self) -> None:
        if self.media_type is None:
            defaults = parts.infer_disk_defaults(self.capacity_gb)
            self.media_type = defaults["media_type"]
            self.rpm = self.rpm if self.rpm is not None else defaults["rpm"]


@dataclass
class ExtraLine:
    category: str
    manufacturer: str
    model: str
    quantity: int = 1


def _install(session: Session, config_id: int, *, category: str, manufacturer: str, model: str | None, quantity: int, **spec_kwargs) -> None:
    """Find-or-create the part, stock it, then immediately allocate it into
    the config - net effect on spare-parts inventory is zero, since these
    parts arrived already installed in this machine rather than as loose
    stock."""
    part = parts.get_or_create_part(session, category=category, manufacturer=manufacturer, model=model, **spec_kwargs)
    inventory.add_stock(session, part_id=part.id, quantity=quantity)
    configs.allocate_part(session, config_id=config_id, part_id=part.id, quantity=quantity)


def receive_machine(
    session: Session,
    *,
    machine_kwargs: dict,
    config_name: str,
    sale_price: Decimal | None = None,
    cpu: ExtraLine | None = None,
    ram_lines: list[RamLine] | None = None,
    disk_lines: list[DiskLine] | None = None,
    nic: ExtraLine | None = None,
    raid_card: ExtraLine | None = None,
    extras: list[ExtraLine] | None = None,
) -> tuple[Machine, Config]:
    """Add a machine and, in one step, record everything it came installed
    with: CPU, RAM, disks, a NIC/daughter card, a RAID card, and any other
    non-standard PCIe cards. Builds a draft config on the machine with all
    of it allocated, ready to price and mark available."""
    machine = machines.add_machine(session, **machine_kwargs)
    config = configs.create_config(session, name=config_name, machine_id=machine.id, sale_price=sale_price)

    if cpu is not None:
        _install(session, config.id, category="cpu", manufacturer=cpu.manufacturer, model=cpu.model, quantity=cpu.quantity)

    for line in ram_lines or []:
        _install(
            session,
            config.id,
            category="ram",
            manufacturer=line.manufacturer,
            model=None,
            quantity=line.quantity,
            capacity_gb=line.capacity_gb,
            speed_mhz=line.speed_mhz,
            module_type=line.module_type,
            module_form=line.module_form,
            ecc=line.ecc,
        )

    for line in disk_lines or []:
        _install(
            session,
            config.id,
            category="disk",
            manufacturer=line.manufacturer,
            model=None,
            quantity=line.quantity,
            capacity_gb=line.capacity_gb,
            interface=line.interface,
            media_type=line.media_type,
            rpm=line.rpm,
        )

    if nic is not None:
        _install(session, config.id, category="nic", manufacturer=nic.manufacturer, model=nic.model, quantity=nic.quantity)

    if raid_card is not None:
        _install(
            session,
            config.id,
            category="raid_card",
            manufacturer=raid_card.manufacturer,
            model=raid_card.model,
            quantity=raid_card.quantity,
        )

    for extra in extras or []:
        _install(
            session,
            config.id,
            category=extra.category,
            manufacturer=extra.manufacturer,
            model=extra.model,
            quantity=extra.quantity,
        )

    session.refresh(config)
    return machine, config
