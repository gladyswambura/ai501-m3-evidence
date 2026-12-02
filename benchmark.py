import asyncio
import math
import os
import time

from evidence.data import make_records
from evidence.journal import read
from evidence.network import Network
from evidence.service import EvidenceService

SECONDS = 3


def percentile(values, p):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * p / 100) - 1)]


async def run(rate, drop_rate, safe):
    for name in ("bench.journal", "bench.log"):
        if os.path.exists(name):
            os.remove(name)
    service = EvidenceService("bench.journal", "bench.log", safe=safe)
    await service.start()
    network = Network(service, drop_rate=drop_rate, seed=9)
    records = make_records(rate * SECONDS, seed=3)
    latencies = []
    begin = time.perf_counter()

    async def one(record):
        sent = time.perf_counter()
        await network.send(record)
        latencies.append(time.perf_counter() - sent)

    tasks = []
    for i, record in enumerate(records):
        planned = begin + i / rate
        wait = planned - time.perf_counter()
        if wait > 0.002:
            await asyncio.sleep(wait)
        tasks.append(asyncio.create_task(one(record)))
    await asyncio.gather(*tasks)
    elapsed = time.perf_counter() - begin
    await service.stop()
    stored = len(read("bench.journal"))

    print(f"safe={safe} drop={drop_rate:.0%} target={rate}/s sent={len(records)} "
          f"lost={len(records) - stored} dropped_messages="
          f"{network.lost_requests + network.lost_replies}")
    print(f"   achieved={len(records) / elapsed:.0f}/s  " + "  ".join(
        f"P{p}={percentile(latencies, p) * 1000:.2f}ms" for p in (50, 90, 99, 99.9)),
        flush=True)


async def main():
    for safe in (True, False):
        for drop_rate in (0.0, 0.3):
            for rate in (1000, 10000):
                await run(rate, drop_rate, safe)


if __name__ == "__main__":
    asyncio.run(main())