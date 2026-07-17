# Server Store

Inventory, config-building, and invoicing for a refurbished server business
(machines bought as barebones, built up into sellable configs from spare
parts, sold to customers on marketplaces like Bobshop).

## How it fits together

1. **Receive a machine** - a barebone/chassis you bought, plus everything it
   came installed with (RAM, disks, NIC/daughter card, RAID card, extra PCIe
   cards) in one go. This builds a draft config on the machine with it all
   allocated. (Or add a bare machine and stock/allocate parts separately if
   you're building configs from spare-parts stock instead - see below.)
2. **Mark it available**, then **sell it** to a customer. This creates an
   order, marks the config/machine sold, and auto-generates an invoice with
   a gap-free internal number (`INV-<year>-<seq>`) alongside an optional
   external reference (e.g. a Bobshop order id).
3. **Generate the invoice PDF** and send it to the customer yourself.

Both the CLI and the local web app drive the same service layer
(`src/server_store/services/`), so data created in one shows up in the
other immediately.

## Setup

Requires Postgres and [uv](https://docs.astral.sh/uv/). The database is
hosted on [Neon](https://neon.tech) (free tier) so more than one person can
use the same live data - ask whoever set it up for the connection string,
or create your own Neon project if starting fresh.

```bash
cp .env.example .env   # then set DATABASE_URL to your Neon connection string
uv sync
uv run alembic upgrade head
```

`DATABASE_URL` needs the `postgresql+psycopg://` scheme (not plain
`postgresql://`) and Neon's connection string already includes
`?sslmode=require`, which is required. To run against a local Postgres
instead, `createdb server_store` and use
`postgresql+psycopg://<user>@/server_store`.

### Resetting/bootstrapping the database

```bash
uv run store db reset          # wipes ALL data on whatever DATABASE_URL points to - prompts first
uv run store db reset --yes    # same, no prompt (careful - this is the shared Neon DB by default)
uv run store db seed           # just bootstrap catalog data, without deleting anything
```

`reset` prints which DB host it's about to wipe before asking for
confirmation, since `DATABASE_URL` is a shared database by default, not a
disposable local one. It re-seeds automatically afterward unless you pass
`--no-seed`. Seeding inserts baseline `Part` catalog rows (zero stock, no
fake `Machine`/inventory) for common CPU models and the RAID/NIC options
listed in `KNOWN_SERVER_ACCESSORIES` - it's idempotent, safe to run
repeatedly. Manufacturer/capacity autocomplete for machines and RAM/disk
never depended on the database in the first place (`seed_suggestions.py`
constants always apply); CPU/NIC/RAID-card free-text model autocomplete
did depend on the database until this, since there was no static fallback
list for those - `db seed` (or a fresh `db reset`) is what backs it now.

## CLI

```bash
uv run store --help

# Receive a machine with everything it came with, in one shot:
uv run store machine receive --manufacturer Dell --model "PowerEdge R730" \
  --ram "8|32|2666|DDR4|ecc|Samsung" --ram "8|16|2666|DDR4|ecc|Samsung" \
  --disk "8|600|SAS|Seagate" \
  --nic "Dell|Broadcom 5720 QP 1GbE NDC" --raid "Dell|PERC H730" \
  --extra "gpu|NVIDIA|Tesla P4|1" \
  --condition refurbished --source "Bulk lot auction" --sale-price 1800
  # --ram is repeatable: 'qty|capacity_gb|speed_mhz|module_type|ecc|manufacturer'
  # (only qty and capacity_gb are required, rest can be left blank between pipes)
  # cpu-sockets/ram-slots are auto-filled for known Dell/HP/Lenovo/Supermicro
  # models (see server_store/seed_suggestions.py) - pass them explicitly to override

# Or add a bare machine and build up its config manually:
uv run store machine add --manufacturer Dell --model "PowerEdge R730" --form-factor "2U rack" \
  --drive-bays 8 --bay-size '2.5"' --psu-count 2 --psu-watts 750 --purchase-price 3500 \
  --purchase-date 2026-07-01 --source "Bulk lot auction" --condition refurbished

uv run store part add --category cpu --manufacturer Intel --model "Xeon E5-2690 v4"

# For ram/disk, prefer structured spec options over typing --model by hand:
# the label ("32GB DDR4-2666 ECC") is generated consistently so differently
# phrased entries can't fragment into separate catalog parts.
uv run store part add --category ram --manufacturer Samsung \
  --capacity-gb 32 --speed-mhz 2666 --module-type DDR4 --ecc

uv run store inventory stock --part-id 1 --quantity 4 --unit-cost 150 --condition used

uv run store config create --name "R730 32-core/128GB" --machine-id 1 --sale-price 1800
uv run store config allocate --config-id 1 --part-id 1 --quantity 2
uv run store config available 1

uv run store customer add --name "Jane Doe" --email jane@example.com
uv run store order sell --config-id 1 --customer-id 1 --external-ref BOB-88221

uv run store invoice generate 1
```

Run `uv run store <noun> --help` (machine, part, inventory, config,
customer, order, invoice) to see every command.

### RAM planner

Given a target total and a machine's RAM slot count, suggests module
size/quantity combinations that reach it - a single size where possible
(e.g. `16 x 32GB`), falling back to a two-size mix for totals that don't
divide evenly into any standard size:

```bash
uv run store config ram-plan --total-gb 512 --machine-id 1
uv run store config ram-plan --total-gb 400 --slots 24   # mixed sizes, e.g. 1x16GB + 3x128GB
```

Same tool is available on a config's detail page in the web app.

### Editing a machine

`store machine edit <id> [options]` (only pass the fields you want to
change) or the "Edit" link on a machine's page in the web app. Every field
that actually changes is recorded as a row in `machine_history` (old value,
new value, timestamp) - `store machine history <id>` or the history table
on the machine's page shows the full trail. Fields resubmitted unchanged
don't generate a history entry.

### Receiving a machine with its parts

`store machine receive` / the web app's `/machines/receive` page adds the
machine and, in one step, records everything it came installed with - CPU,
RAM (mixed sizes included, e.g. 8x32GB + 8x16GB), disks, NIC, RAID card,
and extras. Each line finds-or-creates the catalog part, stocks it, and
immediately allocates it into a new draft config on the machine - net
effect on general spare-parts inventory is zero, since these parts arrived
already installed rather than as loose stock. The web form suggests
commonly-fitted CPUs/RAID controllers/NICs for known models
(`KNOWN_SERVER_ACCESSORIES` in `seed_suggestions.py`) - these are starting
suggestions, not a fact about your specific unit, so check what's actually
fitted. CPU quantity defaults to the known socket count.

RAM/CPU/disk quantities are validated against the machine's known RAM
slots, CPU sockets, and drive bays (when set) - submitting more than fits
is rejected with a clear error before anything is created, rather than
silently over-allocating. RAM speed is a dropdown of standard ECC RDIMM
speeds scoped to whichever DDR generation is selected per row
(`KNOWN_RAM_SPEEDS_MHZ` in `seed_suggestions.py`) - DDR3 offers
800/1066/1333/1600/1866MHz, DDR4 offers 2133/2400/2666/2933/3200MHz, etc.

### Known machine specs

CPU socket count, RAM slot count, and RAM generation (DDR3/DDR4) are fixed
by the chassis, so for common models - DDR3-era included (Dell 12th gen
R620/R720/R820, HP Gen8 DL360p/DL380p/ML350p) as well as DDR4-era
(`server_store/seed_suggestions.py:KNOWN_SERVER_SPECS`) - they're filled in
automatically: on the CLI when you omit `--cpu-sockets`/`--ram-slots`, and
in the web form live as you type the manufacturer/model (plain JS, no build
step) - including defaulting every RAM row's DDR type to match. Drive bay
size (2.5"/3.5"/mixed) and PSU vary per
physical unit even within the same model, so those stay manual - PSU is
entered as count x wattage (e.g. `2 x 750W`) rather than free text.

CPU suggestions follow the right generation per chassis too: E5 v1/v2 for
12th gen Dell/Gen8 HP, E5 v3/v4 for 13th gen/Gen9, and Xeon Scalable
(Silver/Gold/Platinum) for 14th gen Dell (R640/R740/R740xd), HP Gen10,
Lenovo SR630/SR650, and the Supermicro 6029P-WTR - picking the wrong
generation here would suggest CPUs that don't physically fit the socket.

### Disk media type and RPM defaults

Capacity alone predicts media type and speed class well enough in the
enterprise/server market to default from it (`infer_disk_defaults()` in
`services/parts.py`, mirrored in JS for the live web form):

- 146/300/450GB -> 15K RPM SAS HDD
- 600/900/1200/1800/2400GB -> 10K RPM SAS HDD
- 1TB+ round numbers (1000/2000/4000/...) -> 7.2K RPM nearline HDD
- Typical SSD capacity points (200/400/480/512/960/1920GB, ...) -> SSD

These are just defaults - `--media-type`/`--rpm` (CLI) or the per-row
dropdowns (web) override them, for the rare case (a 300GB SAS SSD exists,
it's just uncommon).

### RAM/disk conventions

Server RAM is assumed RDIMM + ECC by default (`store part add --category
ram` and every RAM row in the web forms) - override with `--no-ecc` /
`--module-form UDIMM` (CLI) or the dropdowns (web) if that's genuinely not
what's fitted. Manufacturer and capacity fields autocomplete from a
category-scoped list (RAM: Samsung/SK Hynix/Micron/Kingston/Crucial; disk:
Seagate/WD/Toshiba/HGST/Samsung/Intel/Micron/Kingston; capacities cover the
common enterprise HDD/SSD sizes) - see `KNOWN_RAM_MANUFACTURERS` /
`KNOWN_DISK_MANUFACTURERS` / `KNOWN_*_CAPACITIES_GB` in `seed_suggestions.py`.
Disk interface is SATA / SAS / "NVMe U.2" / "NVMe PCIe" - the U.2 vs PCIe
add-in-card distinction matters for whether it needs a backplane bay or a
free PCIe slot.

### Source / seller

The machine "Source" field is a dropdown of sellers you've bought from
before, seeded with generic categories (bulk lot auction, trade-in, etc.)
and growing from whatever you've typed previously. Picking "+ Add new
business..." reveals a text field to name a new seller - no separate
seller record to manage, it's still just the free-text `source` column
under the hood.

### Avoiding duplicate/near-duplicate parts

`store part add` won't silently create a near-duplicate: it fuzzy-matches
the new manufacturer+model against existing parts in the same category and,
if something similar already exists, prints the matches and stops instead
of creating a new row - re-run with `--confirm` if it really is a different
part. Use `store part find <query>` to search the catalog before adding
anything. Matching is also case/whitespace-normalized, so "Samsung" and
"samsung " reuse the same part.

## Web app

```bash
uv run store-web
# or: uv run uvicorn server_store.web.app:app --reload
```

Then open http://127.0.0.1:8000 - it covers the same workflow through
forms, plus PDF download links on the invoice pages. Manufacturer/model
fields autocomplete from a small seed list of common Dell/HP servers and
component manufacturers (`src/server_store/seed_suggestions.py`), merged
with whatever's already in your database - so it grows as you add real
data. Suggestions render via a small custom JS dropdown
(`static/autocomplete.js`) rather than the native `<datalist>` element -
datalist's suggestion popup turned out to be unreliable in some Chromium
builds (worked fine in Firefox, silently showed nothing in Chromium on the
same machine), so this avoids depending on it at all.

## Data model

- `Machine` - a physical chassis, one row per unit.
- `Part` - catalog entry for a kind of component (e.g. a specific CPU
  model); `InventoryItem` rows track stock lots (quantity, cost, condition)
  against a part.
- `Config` - a machine plus a set of allocated parts (`ConfigPart`); its
  status moves draft -> available -> sold.
- `Customer`, `Order` / `OrderLine`, `Invoice` - the sales side. An order's
  invoice carries both the internal number and an optional external
  reference.

## Later

A public site for customers to configure a build from live inventory is the
next step, sitting on top of the same service layer and database.
