"""Made-up boda boda delivery times. No real riders or customers."""
import random

from evidence.record import SOURCES, ZONES

TYPICAL = {"town": 15, "estate": 25, "outskirts": 40}


def make_records(count, seed):
    rng = random.Random(seed)
    records = []
    for i in range(count):
        zone = rng.choice(ZONES)
        minutes = max(1.0, rng.gauss(TYPICAL[zone], 5))
        if rng.random() < 0.03:  # a few very bad trips: rain, jam, breakdown
            minutes = rng.uniform(120, 400)
        records.append({"id": f"trip-{seed}-{i}", "zone": zone,
                        "source": rng.choice(SOURCES), "minutes": round(minutes, 1)})
    return records