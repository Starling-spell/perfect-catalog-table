# PerfectCatalogTable

Compile a published catalog into a static table with a unique slot for every key. The leader and validators independently download the complete commit-pinned GitHub JSON file, check its SHA-256, and validate its keys and captions. Exact GenLayer consensus covers all normalized rows. Those rows determine every bucket, slot, and stored caption. [GenLayer equivalence principle](https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle)

- `build(coordinate, digest)` accepts a path in `owner/repo/commit/file.json` form and a lowercase SHA-256. The file contains 2–32 `[key, caption]` rows. Keys use lowercase letters, digits, and hyphens, with a maximum length of 32. Captions are printable ASCII, at most 96 characters before trimming. Builds are permissionless and idempotent by digest.
- `get_catalog(digest)` returns provenance and table dimensions.
- `lookup(digest, key)` reads the catalog header, the chosen bucket, and at most one record. It returns the record only when the queried key equals the full key in that slot. Unknown catalogs and absent keys return an empty object.

The first-level hash distributes keys among `n` buckets. Each bucket with `k` records gets `k²` slots and its own seed. The builder checks for collisions explicitly and caps total slot capacity at `4n`. If the bounded seed search fails, the transaction writes no table. This is an FKS-style layout with explicit SHA-256 seed search. [FKS construction notes](https://courses.csail.mit.edu/6.851/spring07/erik/L11.pdf)

```sh
python -m pip install -r requirements-dev.txt
genvm-lint check contracts/PerfectCatalogTable.py
python -m pytest tests -q
```

[StudioNet contract](https://explorer-studio.genlayer.com/address/0xBA5b3c1FE89Ba88EC1a7a5d0E08C347F239F59BA) · [Live verification](LIVE_PROOFS.md) · [Submission](SUBMISSION.md)
