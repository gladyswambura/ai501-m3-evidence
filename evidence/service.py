"""An asyncio service. A record is confirmed only after it is on disk."""
import asyncio
import json
import time
import uuid
from datetime import datetime, timezone

from evidence.journal import Journal, read
from evidence.record import clean
from evidence.stats import summarise


class EvidenceService:
    def __init__(self, journal_path="trips.journal", log_path="events.log",
                 safe=True, queue_size=2000, batch_size=500):
        self.records = read(journal_path)  # recovery happens here
        self.journal = Journal(journal_path, safe)
        self.log = open(log_path, "a", encoding="utf-8")
        self.queue = asyncio.Queue(maxsize=queue_size)
        self.batch_size = batch_size
        self.waiting = {}  # id -> future, for records not yet on disk
        self.writer = None

    async def start(self):
        self.writer = asyncio.create_task(self._write())

    async def stop(self):
        await self.queue.put(None)
        await self.writer
        self.journal.close()
        self.log.close()

    async def submit(self, raw):
        """Returns "saved", "duplicate", "rejected" or "error"."""
        start, trace = time.perf_counter(), str(uuid.uuid4())
        try:
            record = clean(raw)
        except ValueError:
            return self._log(trace, 400, start, "rejected")
        key = record["id"]
        if key in self.records:
            return self._log(trace, 409, start, "duplicate")
        if key in self.waiting:  # the same record is already on its way
            await asyncio.shield(self.waiting[key])
            return self._log(trace, 409, start, "duplicate")
        future = asyncio.get_running_loop().create_future()
        self.waiting[key] = future
        await self.queue.put(record)  # waits when the queue is full
        try:
            await asyncio.shield(future)
        except OSError:
            return self._log(trace, 500, start, "error")
        return self._log(trace, 201, start, "saved")

    def report(self, zone, source=None):
        values = [r["minutes"] for r in self.records.values()
                  if r["zone"] == zone and source in (None, r["source"])]
        return summarise(values)

    async def _write(self):
        stopping = False
        while not stopping:
            batch = [await self.queue.get()]
            while len(batch) < self.batch_size and not self.queue.empty():
                batch.append(self.queue.get_nowait())
            stopping = None in batch
            batch = [r for r in batch if r is not None]
            if not batch:
                continue
            try:
                # the slow disk work runs in another thread
                await asyncio.to_thread(self.journal.save, batch)
            except OSError as error:
                for record in batch:
                    self.waiting.pop(record["id"]).set_exception(error)
                continue
            for record in batch:
                self.records[record["id"]] = record
                self.waiting.pop(record["id"]).set_result(True)

    def _log(self, trace, status, start, answer):
        self.log.write(json.dumps({
            "time": datetime.now(timezone.utc).isoformat(), "trace_id": trace,
            "status": status,
            "latency_us": int((time.perf_counter() - start) * 1_000_000)}) + "\n")
        return answer