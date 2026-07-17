"""Starting seed lists for web UI autocomplete. These are just a head start -
manufacturers/models/sources actually used get merged in from the database
too, so the suggestions grow with real data over time."""

from server_store.services.ram_planner import STANDARD_MODULE_SIZES_GB

KNOWN_SERVER_MODELS: list[tuple[str, str]] = [
    # DDR3-era
    ("Dell", "PowerEdge R620"),
    ("Dell", "PowerEdge R720"),
    ("Dell", "PowerEdge R820"),
    ("HP", "ProLiant DL360p Gen8"),
    ("HP", "ProLiant DL380p Gen8"),
    ("HP", "ProLiant ML350p Gen8"),
    # DDR4-era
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

# CPU socket count, RAM slot count, and RAM generation are fixed by the
# chassis design, so a known (manufacturer, model) can safely pre-fill them
# in the web form. These are the commonly documented specs for stock
# configurations - double check against the exact variant you have before
# trusting an auto-fill, and treat this table as something to extend as you
# add machines.
KNOWN_SERVER_SPECS: dict[tuple[str, str], dict[str, int | str]] = {
    # DDR3-era
    ("Dell", "PowerEdge R620"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR3"},
    ("Dell", "PowerEdge R720"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR3"},
    ("Dell", "PowerEdge R820"): {"cpu_sockets": 4, "ram_slots": 48, "ram_type": "DDR3"},
    ("HP", "ProLiant DL360p Gen8"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR3"},
    ("HP", "ProLiant DL380p Gen8"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR3"},
    ("HP", "ProLiant ML350p Gen8"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR3"},
    # DDR4-era
    ("Dell", "PowerEdge R630"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("Dell", "PowerEdge R730"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("Dell", "PowerEdge R730xd"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("Dell", "PowerEdge R640"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("Dell", "PowerEdge R740"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("Dell", "PowerEdge R740xd"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("HP", "ProLiant DL360 Gen9"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("HP", "ProLiant DL360 Gen10"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("HP", "ProLiant DL380 Gen9"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("HP", "ProLiant DL380 Gen10"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("HP", "ProLiant DL560 Gen9"): {"cpu_sockets": 4, "ram_slots": 48, "ram_type": "DDR4"},
    ("HP", "ProLiant DL560 Gen10"): {"cpu_sockets": 4, "ram_slots": 48, "ram_type": "DDR4"},
    ("HP", "ProLiant ML350 Gen9"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("HP", "ProLiant ML350 Gen10"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("Lenovo", "ThinkSystem SR630"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("Lenovo", "ThinkSystem SR650"): {"cpu_sockets": 2, "ram_slots": 24, "ram_type": "DDR4"},
    ("Supermicro", "SuperServer 6029P-WTR"): {"cpu_sockets": 2, "ram_slots": 16, "ram_type": "DDR4"},
}


def known_specs(manufacturer: str, model: str) -> dict[str, int | str] | None:
    key = (manufacturer.strip().lower(), model.strip().lower())
    normalized = {(m.lower(), mo.lower()): spec for (m, mo), spec in KNOWN_SERVER_SPECS.items()}
    return normalized.get(key)


# Xeon CPUs by generation - which one applies is fixed by the chassis, same
# as RAM generation. A starting point, not exhaustive. "Intel " prefixed to
# match the manufacturer-prefixed convention used by the nic/raid_card lists
# below (split_accessory_name() splits on the first word).
_CPU_E5_V1_V2 = ["Intel Xeon E5-2620 v2", "Intel Xeon E5-2650 v2", "Intel Xeon E5-2670 v2", "Intel Xeon E5-2690 v2"]
_CPU_E5_V3_V4 = [
    "Intel Xeon E5-2620 v3",
    "Intel Xeon E5-2650 v3",
    "Intel Xeon E5-2680 v3",
    "Intel Xeon E5-2690 v3",
    "Intel Xeon E5-2620 v4",
    "Intel Xeon E5-2650 v4",
    "Intel Xeon E5-2680 v4",
    "Intel Xeon E5-2690 v4",
]
# Scalable Gen1 (Skylake-SP) - the Bronze/Silver/Gold/Platinum generation
# used from 14th gen Dell / HP Gen10 onward.
_CPU_SCALABLE_GEN1 = [
    "Intel Xeon Silver 4110",
    "Intel Xeon Silver 4114",
    "Intel Xeon Gold 5118",
    "Intel Xeon Gold 6130",
    "Intel Xeon Gold 6138",
    "Intel Xeon Gold 6148",
    "Intel Xeon Platinum 8160",
    "Intel Xeon Platinum 8176",
]

# What a model *typically* shipped with, for the "receive a machine" quick-entry
# suggestions (CPU / RAID controller / network daughter card options). The
# actual unit may have something else fitted - these are starting
# suggestions, not facts about the specific machine, so double check against
# what's actually installed.
KNOWN_SERVER_ACCESSORIES: dict[tuple[str, str], dict[str, list[str]]] = {
    ("Dell", "PowerEdge R620"): {
        "cpus": _CPU_E5_V1_V2,
        "raid_cards": ["Dell PERC H710", "Dell PERC H710P", "Dell PERC H310"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X520 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R720"): {
        "cpus": _CPU_E5_V1_V2,
        "raid_cards": ["Dell PERC H710", "Dell PERC H710P", "Dell PERC H310"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X520 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R820"): {
        "cpus": _CPU_E5_V1_V2,
        "raid_cards": ["Dell PERC H710P", "Dell PERC H710"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X520 DP 10GbE NDC"],
    },
    ("HP", "ProLiant DL360p Gen8"): {
        "cpus": _CPU_E5_V1_V2,
        "raid_cards": ["HP Smart Array P420i", "HP Smart Array P822"],
        "nics": ["HP FlexibleLOM 331FLR 1GbE", "HP FlexibleLOM 560FLR 10GbE"],
    },
    ("HP", "ProLiant DL380p Gen8"): {
        "cpus": _CPU_E5_V1_V2,
        "raid_cards": ["HP Smart Array P420i", "HP Smart Array P822"],
        "nics": ["HP FlexibleLOM 331FLR 1GbE", "HP FlexibleLOM 560FLR 10GbE"],
    },
    ("HP", "ProLiant ML350p Gen8"): {
        "cpus": _CPU_E5_V1_V2,
        "raid_cards": ["HP Smart Array P420i", "HP Smart Array P822"],
        "nics": ["HP FlexibleLOM 331FLR 1GbE", "HP FlexibleLOM 560FLR 10GbE"],
    },
    ("Dell", "PowerEdge R630"): {
        "cpus": _CPU_E5_V3_V4,
        "raid_cards": ["Dell PERC H730", "Dell PERC H730P", "Dell PERC H330"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X520 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R730"): {
        "cpus": _CPU_E5_V3_V4,
        "raid_cards": ["Dell PERC H730", "Dell PERC H730P", "Dell PERC H330"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X520 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R730xd"): {
        "cpus": _CPU_E5_V3_V4,
        "raid_cards": ["Dell PERC H730", "Dell PERC H730P"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X520 DP 10GbE NDC"],
    },
    ("HP", "ProLiant DL360 Gen9"): {
        "cpus": _CPU_E5_V3_V4,
        "raid_cards": ["HP Smart Array P440ar", "HP Smart Array P840"],
        "nics": ["HP FlexibleLOM 331FLR 1GbE", "HP FlexibleLOM 561FLR 10GbE"],
    },
    ("HP", "ProLiant DL380 Gen9"): {
        "cpus": _CPU_E5_V3_V4,
        "raid_cards": ["HP Smart Array P440ar", "HP Smart Array P840"],
        "nics": ["HP FlexibleLOM 331FLR 1GbE", "HP FlexibleLOM 561FLR 10GbE"],
    },
    ("HP", "ProLiant DL560 Gen9"): {
        "cpus": _CPU_E5_V3_V4,
        "raid_cards": ["HP Smart Array P440ar", "HP Smart Array P840"],
        "nics": ["HP FlexibleLOM 331FLR 1GbE", "HP FlexibleLOM 561FLR 10GbE"],
    },
    ("HP", "ProLiant ML350 Gen9"): {
        "cpus": _CPU_E5_V3_V4,
        "raid_cards": ["HP Smart Array P440ar", "HP Smart Array P840"],
        "nics": ["HP FlexibleLOM 331FLR 1GbE", "HP FlexibleLOM 561FLR 10GbE"],
    },
    # 14th gen Dell / HP Gen10 / Lenovo / Supermicro - Xeon Scalable
    ("Dell", "PowerEdge R640"): {
        "cpus": _CPU_SCALABLE_GEN1,
        "raid_cards": ["Dell PERC H730P", "Dell PERC H330", "Dell PERC HBA330"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X710 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R740"): {
        "cpus": _CPU_SCALABLE_GEN1,
        "raid_cards": ["Dell PERC H730P", "Dell PERC H740P", "Dell PERC HBA330"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X710 DP 10GbE NDC"],
    },
    ("Dell", "PowerEdge R740xd"): {
        "cpus": _CPU_SCALABLE_GEN1,
        "raid_cards": ["Dell PERC H730P", "Dell PERC H740P"],
        "nics": ["Dell Broadcom 5720 QP 1GbE NDC", "Dell Intel X710 DP 10GbE NDC"],
    },
    ("HP", "ProLiant DL360 Gen10"): {
        "cpus": _CPU_SCALABLE_GEN1,
        "raid_cards": ["HPE Smart Array P408i-a", "HPE Smart Array E208i-a"],
        "nics": ["HPE FlexLOM 366FLR 1GbE", "HPE FlexLOM 562FLR 10GbE"],
    },
    ("HP", "ProLiant DL380 Gen10"): {
        "cpus": _CPU_SCALABLE_GEN1,
        "raid_cards": ["HPE Smart Array P408i-a", "HPE Smart Array E208i-a"],
        "nics": ["HPE FlexLOM 366FLR 1GbE", "HPE FlexLOM 562FLR 10GbE"],
    },
    ("Lenovo", "ThinkSystem SR630"): {
        "cpus": _CPU_SCALABLE_GEN1,
        "raid_cards": ["Lenovo ThinkSystem RAID 530-8i", "Lenovo ThinkSystem RAID 930-8i"],
        "nics": ["Lenovo ThinkSystem 4x1GbE OCP", "Lenovo ThinkSystem 2x10GbE OCP"],
    },
    ("Lenovo", "ThinkSystem SR650"): {
        "cpus": _CPU_SCALABLE_GEN1,
        "raid_cards": ["Lenovo ThinkSystem RAID 530-8i", "Lenovo ThinkSystem RAID 930-8i"],
        "nics": ["Lenovo ThinkSystem 4x1GbE OCP", "Lenovo ThinkSystem 2x10GbE OCP"],
    },
    ("Supermicro", "SuperServer 6029P-WTR"): {
        "cpus": _CPU_SCALABLE_GEN1,
        "raid_cards": [],
        "nics": [],
    },
}


def known_accessories(manufacturer: str, model: str) -> dict[str, list[str]] | None:
    key = (manufacturer.strip().lower(), model.strip().lower())
    normalized = {(m.lower(), mo.lower()): acc for (m, mo), acc in KNOWN_SERVER_ACCESSORIES.items()}
    return normalized.get(key)


def all_known_accessory_names() -> dict[str, list[str]]:
    """Flatten KNOWN_SERVER_ACCESSORIES into deduped {"cpu": [...], "nic": [...],
    "raid_card": [...]} full names (e.g. "Dell PERC H730"), for use as
    free-text model autocomplete that doesn't depend on any of these ever
    having been typed into the DB."""
    names: dict[str, set[str]] = {"cpu": set(), "nic": set(), "raid_card": set()}
    for accessories in KNOWN_SERVER_ACCESSORIES.values():
        names["cpu"].update(accessories.get("cpus", []))
        names["nic"].update(accessories.get("nics", []))
        names["raid_card"].update(accessories.get("raid_cards", []))
    return {category: sorted(values) for category, values in names.items()}


def split_accessory_name(name: str) -> tuple[str, str]:
    """"Dell PERC H730" -> ("Dell", "PERC H730") - matches how seed_catalog()
    splits these into Part(manufacturer=..., model=...) rows."""
    manufacturer, _, model = name.partition(" ")
    return manufacturer, model


def all_known_accessory_models() -> dict[str, list[str]]:
    """Same as all_known_accessory_names() but just the model part (post-split),
    matching what's actually stored in the DB - use this for model-only
    autocomplete so it doesn't duplicate against DB-seeded entries."""
    return {
        category: sorted({split_accessory_name(n)[1] for n in names})
        for category, names in all_known_accessory_names().items()
    }


# Flattened (manufacturer, model) pairs for every known CPU, used to seed
# the Part catalog and as a model-autocomplete fallback.
KNOWN_CPU_MODELS: list[tuple[str, str]] = [
    split_accessory_name(name) for name in all_known_accessory_names()["cpu"]
]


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

KNOWN_RAM_MANUFACTURERS: list[str] = ["Samsung", "SK Hynix", "Micron", "Kingston", "Crucial"]

KNOWN_DISK_MANUFACTURERS: list[str] = [
    "Seagate",
    "Western Digital",
    "Toshiba",
    "HGST",
    "Samsung",
    "Intel",
    "Micron",
    "Kingston",
]

# Server-relevant HDD and SSD/NVMe capacities. Not exhaustive - just common
# enough that a datalist saves re-typing the same handful of numbers. See
# infer_disk_defaults() in services/parts.py for which of these default to
# SSD vs 10K/15K/7.2K HDD.
KNOWN_DISK_CAPACITIES_GB: list[int] = [
    146, 200, 300, 400, 450, 480, 512, 600, 800, 900, 960, 1200, 1600, 1800,
    1920, 2000, 2400, 3200, 3840, 4000, 6000, 7680, 8000,
]

KNOWN_RAM_CAPACITIES_GB: list[int] = STANDARD_MODULE_SIZES_GB

# Common ECC RDIMM speeds (MHz) by DDR generation.
KNOWN_RAM_SPEEDS_MHZ: dict[str, list[int]] = {
    "DDR3": [800, 1066, 1333, 1600, 1866],
    "DDR4": [2133, 2400, 2666, 2933, 3200],
    "DDR5": [4800, 5600],
}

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
