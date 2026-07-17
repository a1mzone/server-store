from sqlalchemy import text
from sqlalchemy.orm import Session

from server_store.seed_suggestions import KNOWN_CPU_MODELS, all_known_accessory_names, split_accessory_name
from server_store.services import parts

# Order doesn't matter - CASCADE handles dependents - but listed roughly
# child-to-parent for readability.
TABLES_TO_RESET = [
    "invoices",
    "order_lines",
    "orders",
    "config_parts",
    "configs",
    "inventory_items",
    "machine_history",
    "parts",
    "machines",
    "customers",
    "invoice_counters",
]


def reset_database(session: Session) -> None:
    """Permanently delete all business data. Schema/migrations are untouched."""
    table_list = ", ".join(TABLES_TO_RESET)
    session.execute(text(f"TRUNCATE {table_list} RESTART IDENTITY CASCADE"))
    session.commit()


def seed_catalog(session: Session) -> int:
    """Insert baseline Part catalog rows (zero stock, just catalog entries)
    for common CPU/NIC/RAID-card models, so free-text model autocomplete has
    a real starting point instead of depending entirely on whatever's been
    typed into the DB before. Idempotent - safe to run repeatedly, including
    after reset_database()."""
    count = 0

    for manufacturer, model in KNOWN_CPU_MODELS:
        parts.get_or_create_part(session, category="cpu", manufacturer=manufacturer, model=model)
        count += 1

    for category, names in all_known_accessory_names().items():
        for name in names:
            manufacturer, model = split_accessory_name(name)
            parts.get_or_create_part(session, category=category, manufacturer=manufacturer, model=model)
            count += 1

    return count
