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


# What a model *typically* shipped with, for the "receive a machine" quick-entry
# suggestions (RAID controller / network daughter card options). The actual unit
# may have something else fitted - these are starting suggestions, not facts
# about the specific machine, so double check against what's actually installed.
KNOWN_SERVER_ACCESSORIES: dict[tuple[str, str], dict[str, list[str]]] = {
    ("Dell", "PowerEdge R630"): {
        "raid_cards": ["Dell PERC H730", "Dell PERC H730P", "Dell PERC H330"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X520 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R730"): {
        "raid_cards": ["Dell PERC H730", "Dell PERC H730P", "Dell PERC H330"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X520 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R730xd"): {
        "raid_cards": ["Dell PERC H730", "Dell PERC H730P"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X520 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R640"): {
        "raid_cards": ["Dell PERC H730P", "Dell PERC H330", "Dell PERC HBA330"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X710 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R740"): {
        "raid_cards": ["Dell PERC H730P", "Dell PERC H740P", "Dell PERC HBA330"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X710 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R740xd"): {
        "raid_cards": ["Dell PERC H730P", "Dell PERC H740P"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X710 DP 10GbE NDC"],
    },
    ("HP", "ProLiant DL360 Gen9"): {
        "raid_cards": ["HP Smart Array P440ar", "HP Smart Array P840"],
        "nics": ["HP FlexibleLOM 331FLR 1GbE", "HP FlexibleLOM 561FLR 10GbE"],
    },
    ("HP", "ProLiant DL380 Gen9"): {
        "raid_cards": ["HP Smart Array P440ar", "HP Smart Array P840"],
        "nics": ["HP FlexibleLOM 331FLR 1GbE", "HP FlexibleLOM 561FLR 10GbE"],
    },
    ("HP", "ProLiant DL360 Gen10"): {
        "raid_cards": ["HPE Smart Array P408i-a", "HPE Smart Array E208i-a"],
        "nics": ["HPE FlexLOM 366FLR 1GbE", "HPE FlexLOM 562FLR 10GbE"],
    },
    ("HP", "ProLiant DL380 Gen10"): {
        "raid_cards": ["HPE Smart Array P408i-a", "HPE Smart Array E208i-a"],
        "nics": ["HPE FlexLOM 366FLR 1GbE", "HPE FlexLOM 562FLR 10GbE"],
    },
    ("Lenovo", "ThinkSystem SR630"): {
        "raid_cards": ["Lenovo ThinkSystem RAID 530-8i", "Lenovo ThinkSystem RAID 930-8i"],
        "nics": ["Lenovo ThinkSystem 4x1GbE OCP", "Lenovo ThinkSystem 2x10GbE OCP"],
    },
    ("Lenovo", "ThinkSystem SR650"): {
        "raid_cards": ["Lenovo ThinkSystem RAID 530-8i", "Lenovo ThinkSystem RAID 930-8i"],
        "nics": ["Lenovo ThinkSystem 4x1GbE OCP", "Lenovo ThinkSystem 2x10GbE OCP"],
    },
}


def known_accessories(manufacturer: str, model: str) -> dict[str, list[str]] | None:
    key = (manufacturer.strip().lower(), model.strip().lower())
    normalized = {(m.lower(), mo.lower()): acc for (m, mo), acc in KNOWN_SERVER_ACCESSORIES.items()}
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
