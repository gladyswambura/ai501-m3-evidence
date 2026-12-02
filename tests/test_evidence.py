import asyncio
import json
import random

import pytest

from evidence.data import make_records
from evidence.journal import Journal, read
from evidence.network import Network
from evidence.record import clean
from evidence.service import EvidenceService
from evidence.stats import interval, summarise, trimmed_mean

GOOD = {"id": "a", "zone": "town", "source": "rider_app", "minutes": 12}


def with_service(tmp_path, work, **options):
    async def go():
        service = EvidenceService(tmp_path / "j", tmp_path / "log", **options)
        await service.start()
        try:
            return await work(service)
        finally:
            await service.stop()
    return asyncio.run(go())


def test_one_extreme_value_breaks_the_mean():
    values = [20] * 99 + [600]
    report = summarise(values)
    assert report["mean"] > 25
    assert report["median"] == 20
    assert trimmed_mean(values) == 20


def test_interval_surrounds_the_mean():
    low, high = interval(list(range(100)))
    assert low < 49.5 < high


def test_too_little_evidence():
    assert summarise([1, 2, 3])["conclusion"] == "not enough evidence"


@pytest.mark.parametrize("change", [
    {"id": ""}, {"id": 5}, {"zone": "moon"}, {"source": "rumour"}, {"minutes": 0},
    {"minutes": float("nan")}, {"minutes": 10 ** 400}, {"minutes": True}, {"minutes": "9"}])
def test_bad_records(change):
    with pytest.raises(ValueError):
        clean({**GOOD, **change})


def test_fuzz():
    rng = random.Random(4)
    junk = [None, True, -1, 0, 5, 1e308, float("inf"), "", "town", "rider_app", [], {}]
    for _ in range(3000):
        record = {k: rng.choice(junk) for k in GOOD if rng.random() < 0.9}
        try:
            clean(record)
        except ValueError:
            pass
    with pytest.raises(ValueError):
        clean(None)


def test_saved_duplicate_rejected_and_logged(tmp_path):
    async def work(service):
        first = await asyncio.gather(service.submit(GOOD), service.submit(GOOD))
        return first + [await service.submit(GOOD), await service.submit({})]
    assert with_service(tmp_path, work) == ["saved", "duplicate", "duplicate", "rejected"]
    statuses = [json.loads(x)["status"] for x in (tmp_path / "log").read_text().splitlines()]
    assert sorted(statuses) == [201, 400, 409, 409]


def test_nothing_lost_with_30_percent_drops(tmp_path):
    records = make_records(500, seed=8)

    async def work(service):
        network = Network(service, drop_rate=0.3, seed=1)
        answers = await asyncio.gather(*(network.send(r) for r in records))
        assert network.lost_replies > 0 and network.lost_requests > 0
        assert "gave up" not in answers
        return service.report("town")
    assert with_service(tmp_path, work, safe=False, queue_size=20)["count"] > 30
    assert len(read(tmp_path / "j")) == 500


def test_network_can_give_up(tmp_path):
    async def work(service):
        return await Network(service, drop_rate=2.0, max_tries=2).send(GOOD)
    assert with_service(tmp_path, work) == "gave up"


def test_restart_after_half_written_line(tmp_path):
    path = tmp_path / "j"
    path.write_text(json.dumps(GOOD) + '\n{"id": "half', encoding="utf-8")
    journal = Journal(path)
    journal.save([{**GOOD, "id": "b"}])
    journal.close()
    assert sorted(read(path)) == ["a", "b"]


def test_disk_error_is_reported_not_raised(tmp_path):
    async def work(service):
        def fail(batch):
            raise OSError("disk full")
        service.journal.save = fail
        return await service.submit(GOOD)
    assert with_service(tmp_path, work) == "error"