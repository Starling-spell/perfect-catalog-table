# StudioNet verification

Deployment and both builds reached `FINALIZED` with `SUCCESS` and `MAJORITY_AGREE`. Each receipt records validator execution. The deployed source matched commit `1f30094b5b2232ac6c3ba2188215d715af5d95f9`.

- [StudioNet contract](https://explorer-studio.genlayer.com/address/0xBA5b3c1FE89Ba88EC1a7a5d0E08C347F239F59BA) · [Deployment receipt](https://explorer-studio.genlayer.com/transactions/0x845e3c88a2cd3a2b085498e9b11867fe45348b579c16f0d7abc67ca18441b5b8)
- Eight cards occupied distinct slots in a 14-slot address space. `brass-compass`, `field-lens`, and `tin-gauge` shared bucket 0. `unknown-1` mapped to the occupied `oak-rule` slot and returned an empty result. [Pinned cards](https://github.com/Starling-spell/perfect-catalog-table/blob/1f30094b5b2232ac6c3ba2188215d715af5d95f9/fixtures/cards.json) · [Build receipt](https://explorer-studio.genlayer.com/transactions/0x5b82d9119b00b894a0ed819c06ee5c767c8a48a2682f065304b322b7e310c265)
- The loan catalog returned a different caption for `linen-map`. Reading that key from the original digest still returned `Hand-colored harbor plan`. [Pinned loan cards](https://github.com/Starling-spell/perfect-catalog-table/blob/1f30094b5b2232ac6c3ba2188215d715af5d95f9/fixtures/loan-cards.json) · [Build receipt](https://explorer-studio.genlayer.com/transactions/0x0add8b326a271f6ff3fc43cabc75e832ae7346fee177c1506d5b77de2d2b2f76)

Run `node scripts/live.mjs --verify-only` to check the receipts and query results through read-only RPC. [Machine-readable results](PROOFS.json)
