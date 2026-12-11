# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
import hashlib
import json
import re

from genlayer import *


PATH = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/[0-9a-f]{40}/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.json")
DIGEST = re.compile(r"[0-9a-f]{64}")
KEY = re.compile(r"[a-z0-9][a-z0-9-]{0,31}")
CAPTION = re.compile(r"[ -~]{1,96}")


def read_catalog(url, digest):
    response = gl.nondet.web.get(url)
    body = response.body
    if response.status != 200 or body is None or not 1 <= len(body) <= 4096:
        raise gl.vm.UserError("Pinned catalog unavailable or oversized")
    if hashlib.sha256(body).hexdigest() != digest:
        raise gl.vm.UserError("Pinned catalog digest mismatch")
    try:
        rows = json.loads(body.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise gl.vm.UserError("Expected a JSON catalog") from error
    if type(rows) is not list or not 2 <= len(rows) <= 32:
        raise gl.vm.UserError("Expected 2 to 32 catalog rows")
    seen = set()
    normalized = []
    for row in rows:
        if (type(row) is not list or len(row) != 2 or type(row[0]) is not str or type(row[1]) is not str
                or not KEY.fullmatch(row[0]) or not CAPTION.fullmatch(row[1]) or not row[1].strip()):
            raise gl.vm.UserError("Expected a catalog key and a printable caption")
        key, caption = row
        if key in seen:
            raise gl.vm.UserError("Duplicate catalog key")
        seen.add(key)
        normalized.append([key, caption.strip()])
    return sorted(normalized)


def hash_index(level, seed, key, capacity):
    message = f"perfect-catalog-table/v1:{level}:{seed}:{key}".encode("ascii")
    return int.from_bytes(hashlib.sha256(message).digest()[:8], "big") % capacity


def secondary_layout(bucket):
    capacity = len(bucket) ** 2
    for seed in range(128):
        offsets = [hash_index(2, seed, key, capacity) for key, _ in bucket]
        if len(set(offsets)) == len(bucket):
            return seed, offsets
    return None


def compile_table(rows):
    count = len(rows)
    for primary_seed in range(64):
        buckets = [[] for _ in rows]
        for key, caption in rows:
            buckets[hash_index(1, primary_seed, key, count)].append((key, caption))
        total_slots = sum(len(bucket) ** 2 for bucket in buckets)
        if total_slots > 4 * count:
            continue

        sections = {}
        slots = {}
        base = 0
        for bucket_id, bucket in enumerate(buckets):
            if not bucket:
                continue
            placement = secondary_layout(bucket)
            if placement is None:
                break
            seed, offsets = placement
            capacity = len(bucket) ** 2
            sections[bucket_id] = [base, capacity, seed]
            for relative, row in zip(offsets, bucket):
                slots[base + relative] = row
            base += capacity
        else:
            return primary_seed, total_slots, sections, slots
    raise gl.vm.UserError("No collision-free layout in the configured seed search")


class PerfectCatalogTable(gl.Contract):
    headers: TreeMap[str, str]
    sections: TreeMap[str, str]
    slots: TreeMap[str, str]

    def __init__(self):
        pass

    @gl.public.write
    def build(self, coordinate: str, digest: str) -> dict:
        if (len(coordinate) > 240 or not PATH.fullmatch(coordinate)
                or coordinate.split("/")[1] in (".", "..") or not DIGEST.fullmatch(digest)):
            raise gl.vm.UserError("Expected a commit-pinned catalog path and lowercase SHA-256")
        if digest in self.headers:
            return json.loads(self.headers[digest])
        url = "https://raw.githubusercontent.com/" + coordinate

        def acquire():
            return read_catalog(url, digest)

        rows = gl.eq_principle.strict_eq(acquire)
        seed, capacity, sections, slots = compile_table(rows)
        header = {"url": url, "sha256": digest, "record_count": len(rows), "primary_seed": seed,
                  "total_slots": capacity, "secondary_tables": len(sections),
                  "multi_record_buckets": sum(section[1] > 1 for section in sections.values())}
        for bucket, section in sections.items():
            self.sections[f"{digest}:{bucket}"] = json.dumps(section)
        for slot, row in slots.items():
            self.slots[f"{digest}:{slot}"] = json.dumps(row)
        self.headers[digest] = json.dumps(header, sort_keys=True)
        return header

    @gl.public.view
    def get_catalog(self, digest: str) -> dict:
        if not DIGEST.fullmatch(digest):
            raise gl.vm.UserError("Expected a lowercase SHA-256")
        return json.loads(self.headers.get(digest, "{}"))

    @gl.public.view
    def lookup(self, digest: str, key: str) -> dict:
        if not DIGEST.fullmatch(digest) or not KEY.fullmatch(key):
            raise gl.vm.UserError("Expected a lowercase SHA-256 and a valid key")
        header = json.loads(self.headers.get(digest, "{}"))
        if not header:
            return {}
        bucket = hash_index(1, header["primary_seed"], key, header["record_count"])
        section = self.sections.get(f"{digest}:{bucket}", "")
        if not section:
            return {}
        base, capacity, seed = json.loads(section)
        slot = base + hash_index(2, seed, key, capacity)
        row = self.slots.get(f"{digest}:{slot}", "")
        if not row:
            return {}
        stored_key, caption = json.loads(row)
        if stored_key != key:
            return {}
        return {"key": key, "caption": caption, "bucket": bucket, "slot": slot}
