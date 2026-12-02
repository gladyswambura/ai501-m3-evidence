"""Every record must say who it is, where, how long, and where it came from."""

ZONES = ("town", "estate", "outskirts")
SOURCES = ("rider_app", "customer_call")


def clean(record):
    if not isinstance(record, dict):
        raise ValueError("record must be a dictionary")
    key = record.get("id")
    if not isinstance(key, str) or not 0 < len(key) <= 64:
        raise ValueError("id must be text of 1 to 64 characters")
    if record.get("zone") not in ZONES:
        raise ValueError("unknown zone")
    if record.get("source") not in SOURCES:
        raise ValueError("unknown source")
    minutes = record.get("minutes")
    if type(minutes) not in (int, float) or not 1 <= minutes <= 600:
        raise ValueError("minutes must be from 1 to 600")
    return {"id": key, "zone": record["zone"], "source": record["source"], "minutes": minutes}