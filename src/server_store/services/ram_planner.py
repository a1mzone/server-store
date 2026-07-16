from dataclasses import dataclass

# Common DDR3/DDR4 ECC module sizes you'd actually find in refurb server stock.
STANDARD_MODULE_SIZES_GB = [4, 8, 16, 32, 64, 128, 256]

MAX_MIXED_RESULTS = 6


@dataclass
class RamPlan:
    modules: list[tuple[int, int]]  # [(quantity, size_gb), ...]
    slots_used: int
    total_gb: int

    @property
    def mixed(self) -> bool:
        return len(self.modules) > 1

    def label(self) -> str:
        return " + ".join(f"{qty} x {size}GB" for qty, size in self.modules)


def plan_ram(target_gb: int, max_slots: int, sizes: list[int] | None = None) -> list[RamPlan]:
    """Suggest module combinations that add up to exactly target_gb within
    max_slots. Prefers a single module size; falls back to a two-size mix
    for targets that don't divide evenly (e.g. an odd total, or a slot count
    that doesn't fit any single size cleanly)."""
    if target_gb <= 0 or max_slots <= 0:
        return []
    sizes = sorted(sizes or STANDARD_MODULE_SIZES_GB)

    uniform: list[RamPlan] = []
    for size in sizes:
        if target_gb % size == 0:
            qty = target_gb // size
            if 0 < qty <= max_slots:
                uniform.append(RamPlan(modules=[(qty, size)], slots_used=qty, total_gb=target_gb))
    uniform.sort(key=lambda p: p.slots_used)

    mixed: list[RamPlan] = []
    for i, size1 in enumerate(sizes):
        for size2 in sizes[i + 1 :]:
            max_qty1 = min(max_slots, target_gb // size1)
            for qty1 in range(1, max_qty1 + 1):
                remainder = target_gb - qty1 * size1
                if remainder <= 0:
                    break
                if remainder % size2 != 0:
                    continue
                qty2 = remainder // size2
                if qty2 < 1:
                    continue
                if qty1 + qty2 > max_slots:
                    continue
                mixed.append(
                    RamPlan(modules=[(qty1, size1), (qty2, size2)], slots_used=qty1 + qty2, total_gb=target_gb)
                )
    mixed.sort(key=lambda p: p.slots_used)
    mixed = mixed[:MAX_MIXED_RESULTS]

    return uniform + mixed
