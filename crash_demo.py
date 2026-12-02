import asyncio
import os
import sys

from evidence.data import make_records
from evidence.service import EvidenceService

PATH = "crash.journal"


async def crash():
    if os.path.exists(PATH):
        os.remove(PATH)
    service = EvidenceService(PATH, "crash.log")
    await service.start()
    await asyncio.gather(*(service.submit(r) for r in make_records(200, seed=2)))
    with open(PATH, "a", encoding="utf-8") as f:
        f.write('{"id": "half')  # pretend power failed during a write
    print("200 records confirmed, now stopping suddenly", flush=True)
    os._exit(1)


async def recover():
    service = EvidenceService(PATH, "crash.log")
    print("recovered:", len(service.records))
    await service.start()
    await service.stop()


asyncio.run(crash() if sys.argv[1] == "crash" else recover())