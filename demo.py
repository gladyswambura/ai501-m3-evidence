import asyncio
import os
from collections import Counter

from evidence.data import make_records
from evidence.network import Network
from evidence.service import EvidenceService
from evidence.stats import summarise


async def main():
    if os.path.exists("data/trips.journal"):
        os.remove("data/trips.journal")
    os.makedirs("data", exist_ok=True)
    service = EvidenceService("data/trips.journal", "data/events.log")
    await service.start()
    network = Network(service, drop_rate=0.3, seed=5)
    records = make_records(3000, seed=1)
    answers = await asyncio.gather(*(network.send(r) for r in records))

    print("answers:", dict(Counter(answers)))
    print("lost requests:", network.lost_requests, "lost replies:", network.lost_replies)
    print("stored:", len(service.records), "of", len(records))
    for zone in ("town", "estate", "outskirts"):
        r = service.report(zone)
        print(f"{zone:9} n={r['count']} mean={r['mean']:.1f} ({r['low']:.1f} to {r['high']:.1f}) "
              f"median={r['median']:.1f} trimmed={r['trimmed_mean']:.1f} largest={r['largest']:.0f}")
    print("5 records only:", summarise([10, 12, 15, 11, 14]))
    await service.stop()


asyncio.run(main())