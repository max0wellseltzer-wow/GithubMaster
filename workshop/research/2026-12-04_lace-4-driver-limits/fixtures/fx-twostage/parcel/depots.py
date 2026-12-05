"""Depot planning: spread parcels over depots by remaining capacity."""
from dataclasses import dataclass, field


@dataclass
class Depot:
    name: str
    capacity: int
    loaded: list = field(default_factory=list)

    @property
    def free(self) -> int:
        return self.capacity - len(self.loaded)

    def accept(self, parcel_id: str) -> None:
        if self.free <= 0:
            raise OverflowError(f"{self.name} is full")
        self.loaded.append(parcel_id)


def assign(parcel_ids, depots) -> dict:
    """Give each parcel to the depot with the most free space, ties broken by name.

    Returns a mapping of parcel id to depot name. Raises OverflowError when no depot has room.
    """
    result = {}
    for parcel_id in parcel_ids:
        open_depots = [d for d in depots if d.free > 0]
        if not open_depots:
            raise OverflowError(f"no room for {parcel_id}")
        target = max(open_depots, key=lambda d: (d.free, -ord(d.name[0]), d.name))
        target.accept(parcel_id)
        result[parcel_id] = target.name
    return result


def utilisation(depots) -> dict:
    """Percentage of capacity used at each depot, rounded to one decimal place."""
    out = {}
    for depot in depots:
        if depot.capacity == 0:
            out[depot.name] = 0.0
        else:
            out[depot.name] = round(100 * len(depot.loaded) / depot.capacity, 1)
    return out


def busiest(depots):
    """The depot with the highest utilisation, or None when the list is empty."""
    if not depots:
        return None
    return max(depots, key=lambda d: (len(d.loaded) / d.capacity if d.capacity else 0.0, d.name))


def batches(parcel_ids, size: int):
    """Yield consecutive batches of at most `size` parcel ids."""
    if size < 1:
        raise ValueError("size must be at least 1")
    for start in range(0, len(parcel_ids), size):
        yield list(parcel_ids[start:start + size])


def summary(depots) -> str:
    """One line per depot: name, loaded count and capacity."""
    return "\n".join(f"{d.name}: {len(d.loaded)}/{d.capacity}" for d in depots)
