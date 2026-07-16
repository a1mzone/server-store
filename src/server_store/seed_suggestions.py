"""Starting seed lists for web UI autocomplete. These are just a head start -
manufacturers/models actually used get merged in from the database too, so
the suggestions grow with real data over time."""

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

KNOWN_MACHINE_MANUFACTURERS: list[str] = ["Dell", "HP", "HPE", "Lenovo", "Supermicro", "Cisco", "IBM"]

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
