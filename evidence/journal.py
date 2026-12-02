"""An append-only file. Many records share one disk save (group commit)."""
import json
import os


def read(path):
    records = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    record = json.loads(line)
                    records[record["id"]] = record
                except (json.JSONDecodeError, KeyError, TypeError):
                    continue  # a half-written line after a crash
    return records


class Journal:
    def __init__(self, path, safe=True):
        self.safe = safe
        torn = False
        if os.path.exists(path) and os.path.getsize(path):
            with open(path, "rb") as f:
                f.seek(-1, os.SEEK_END)
                torn = f.read(1) != b"\n"
        self.file = open(path, "a", encoding="utf-8")
        if torn:
            self.file.write("\n")  # keep new records off the broken line

    def save(self, records):
        self.file.write("".join(json.dumps(r) + "\n" for r in records))
        self.file.flush()
        if self.safe:
            os.fsync(self.file.fileno())

    def close(self):
        self.file.close()