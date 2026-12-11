# PerfectCatalogTable — Collision-Free Lookups from Published Catalogs

**Contribution type**

Builder → Intelligent Contracts

PerfectCatalogTable builds reusable lookup tables from published records. The leader and validators independently fetch a commit-pinned catalog, verify its SHA-256, and compare every normalized key and caption. The accepted records determine the bucket layout and the value stored at each slot.

The contract uses a two-level perfect hash table. Keys can share a first-level bucket, but a separate seed gives each key in that bucket a unique slot. Lookup checks the full key at the computed slot, so a missing key receives no match even if it lands on an occupied slot. Each source digest has its own immutable table and anyone can build or query it.

The synthetic eight-record fixture fits in 14 slots. Three records share one first-level bucket and occupy separate second-level slots. A second catalog contains an overlapping key with a different published caption, and each lookup returns the value for its own catalog digest.

StudioNet finalized the deployment and both builds. Live reads verified all 11 published records across the two catalogs, including the different captions for `linen-map`. A missing key mapped to an occupied slot and returned no match. GenVM lint and four direct tests passed.

[GitHub](https://github.com/Starling-spell/perfect-catalog-table) · [StudioNet contract](https://explorer-studio.genlayer.com/address/0xBA5b3c1FE89Ba88EC1a7a5d0E08C347F239F59BA) · [Live verification](LIVE_PROOFS.md)
