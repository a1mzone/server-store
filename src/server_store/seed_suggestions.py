"""Starting seed lists for web UI autocomplete. These are just a head start -
manufacturers/models/sources actually used get merged in from the database
too, so the suggestions grow with real data over time."""

KNOWN_SERVER_MODELS: list[tuple[str, str]] = [
    ("Dell", "PowerEdge R430"),
    ("Dell", "PowerEdge R530"),
    ("Dell", "PowerEdge R630"),
    ("Dell", "PowerEdge R730"),
    ("Dell", "PowerEdge R730xd"),
    ("Dell", "PowerEdge R640"),
    ("Dell", "PowerEdge R740"),
    ("Dell", "PowerEdge R740xd"),
    ("HP", "ProLiant DL360 Gen9"),
    ("HP", "ProLiant DL360 Gen10"),
    ("HP", "ProLiant DL380 Gen9"),
    ("HP", "ProLiant DL380 Gen10"),
    ("HP", "ProLiant DL560 Gen9"),
    ("HP", "ProLiant DL560 Gen10"),
    ("HP", "ProLiant ML350 Gen9"),
    ("HP", "ProLiant ML350 Gen10"),
    ("Lenovo", "ThinkSystem SR630"),
    ("Lenovo", "ThinkSystem SR650"),
    ("Supermicro", "SuperServer 6029P-WTR"),
]

# CPU socket count and RAM slot count are fixed by the chassis design, so a
# known (manufacturer, model) can safely pre-fill them in the web form.
# These are the commonly documented specs for stock configurations - double
# check against the exact variant you have before trusting an auto-fill,
# and treat this table as something to extend as you add machines.
KNOWN_SERVER_SPECS: dict[tuple[str, str], dict[str, int]] = {
    ("Dell", "PowerEdge R630"): {"cpu_sockets": 2, "ram_slots": 24},
    ("Dell", "PowerEdge R730"): {"cpu_sockets": 2, "ram_slots": 24},
    ("Dell", "PowerEdge R730xd"): {"cpu_sockets": 2, "ram_slots": 24},
    ("Dell", "PowerEdge R640"): {"cpu_sockets": 2, "ram_slots": 24},
    ("Dell", "PowerEdge R740"): {"cpu_sockets": 2, "ram_slots": 24},
    ("Dell", "PowerEdge R740xd"): {"cpu_sockets": 2, "ram_slots": 24},
    ("HP", "ProLiant DL360 Gen9"): {"cpu_sockets": 2, "ram_slots": 24},
    ("HP", "ProLiant DL360 Gen10"): {"cpu_sockets": 2, "ram_slots": 24},
    ("HP", "ProLiant DL380 Gen9"): {"cpu_sockets": 2, "ram_slots": 24},
    ("HP", "ProLiant DL380 Gen10"): {"cpu_sockets": 2, "ram_slots": 24},
    ("HP", "ProLiant DL560 Gen9"): {"cpu_sockets": 4, "ram_slots": 48},
    ("HP", "ProLiant DL560 Gen10"): {"cpu_sockets": 4, "ram_slots": 48},
    ("HP", "ProLiant ML350 Gen9"): {"cpu_sockets": 2, "ram_slots": 24},
    ("HP", "ProLiant ML350 Gen10"): {"cpu_sockets": 2, "ram_slots": 24},
    ("Lenovo", "ThinkSystem SR630"): {"cpu_sockets": 2, "ram_slots": 24},
    ("Lenovo", "ThinkSystem SR650"): {"cpu_sockets": 2, "ram_slots": 24},
    ("Supermicro", "SuperServer 6029P-WTR"): {"cpu_sockets": 2, "ram_slots": 16},
}

def known_specs(manufacturer: str, model: str) -> dict[str, int] | None:
    key = (manufacturer.strip().lower(), model.strip().lower())
    normalized = {(m.lower(), mo.lower()): spec for (m, mo), spec in KNOWN_SERVER_SPECS.items()}
    return normalized.get(key)


KNOWN_MACHINE_MANUFACTURERS: list[str] = ["Dell", "HP", "HPE", "Lenovo", "Supermicro", "Cisco", "IBM"]

KNOWN_MACHINE_SOURCES: list[str] = [
    "Bulk lot auction",
    "Online auction",
    "Trade-in",
    "Local reseller",
    "Direct from client",
    "Liquidation sale",
    "Wholesale supplier",
]

KNOWN_BAY_SIZES: list[str] = ['2.5"', '3.5"', "mixed"]

KNOWN_PART_MANUFACTURERS: list[str] = [
    "Intel",
    "AMD",
    "Samsung",
    "SK Hynix",
    "Micron",
    "Crucial",
    "Kingston",
    "Seagate",
    "Western Digital",
    "Toshiba",
    "Broadcom",
    "LSI",
    "Mellanox",
    "Dell",
    "HPE",
    "NVIDIA",
]
