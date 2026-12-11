import hashlib
import json
import re
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
PREFIX = "Starling-spell/perfect-catalog-table/" + "a" * 40 + "/fixtures/"
HOST = "https://raw.githubusercontent.com/"


@pytest.fixture
def table(direct_deploy, monkeypatch):
    contract = direct_deploy(str(ROOT / "contracts/PerfectCatalogTable.py"))
    module = sys.modules[type(contract._instance).__module__]
    vm = module.gl.vm

    def direct_sandbox(callback):
        # Supply the SDK result envelope that the direct harness lacks.
        try:
            return vm.Return(callback())
        except vm.UserError as error:
            return error

    monkeypatch.setattr(vm, "spawn_sandbox", direct_sandbox)
    return contract, module


def mock_catalog(vm, name, body):
    coordinate = PREFIX + name
    vm.clear_mocks()
    vm.mock_web(re.escape(HOST + coordinate) + "$", {
        "method": "GET", "response": {"status": 200, "headers": {}, "body": body},
    })
    return coordinate, hashlib.sha256(body).hexdigest()


def test_lookup_collisions_and_digest_isolation(table, direct_vm):
    contract, module = table
    args = mock_catalog(direct_vm, "cards.json", (ROOT / "fixtures/cards.json").read_bytes())
    header = contract.build(*args)
    assert direct_vm.run_validator()
    assert header["record_count"] == 8
    assert header["total_slots"] == 14
    assert header["multi_record_buckets"] == 1
    assert contract.get_catalog(args[1]) == header
    assert contract.build(*args) == header

    compass = contract.lookup(args[1], "brass-compass")
    lens = contract.lookup(args[1], "field-lens")
    assert compass["bucket"] == lens["bucket"] == 0
    assert compass["slot"] != lens["slot"]
    assert module.hash_index(1, 0, "unknown-1", 8) == contract.lookup(args[1], "oak-rule")["bucket"]
    assert contract.lookup(args[1], "unknown-1") == {}

    loan = mock_catalog(direct_vm, "loan-cards.json", (ROOT / "fixtures/loan-cards.json").read_bytes())
    contract.build(*loan)
    assert direct_vm.run_validator()
    assert contract.lookup(args[1], "linen-map")["caption"] == "Hand-colored harbor plan"
    assert contract.lookup(loan[1], "linen-map")["caption"] == "Harbor plan on loan to the reading room"
    assert contract.lookup(loan[1], "wooden-case")["caption"] == "Fitted map transport case"
    assert contract.lookup(loan[1], "oak-rule") == {}


def test_validator_rejects_changed_caption(table, direct_vm):
    contract, _ = table
    body = (ROOT / "fixtures/cards.json").read_bytes()
    args = mock_catalog(direct_vm, "cards.json", body)
    contract.build(*args)
    mock_catalog(direct_vm, "cards.json", body.replace(b"harbor plan", b"harbor sketch"))
    assert not direct_vm.run_validator()


def test_duplicate_rejected_before_state_write(table, direct_vm):
    contract, module = table
    body = json.dumps([["same", "First"], ["same", "Second"]]).encode()
    args = mock_catalog(direct_vm, "dupe.json", body)
    with pytest.raises(module.gl.vm.UserError, match="Duplicate catalog key"):
        contract.build(*args)
    assert contract.get_catalog(args[1]) == {}


def test_constructed_tables_map_every_key_to_a_unique_slot(table):
    _, module = table
    for size in range(2, 33):
        for sample in range(4):
            rows = [[f"key-{sample}-{index}", str(index)] for index in range(size)]
            seed, capacity, sections, slots = module.compile_table(rows)
            assert len(slots) == size
            assert capacity <= 4 * size
            for key, caption in rows:
                bucket = module.hash_index(1, seed, key, size)
                offset, length, child_seed = sections[bucket]
                index = offset + module.hash_index(2, child_seed, key, length)
                assert slots[index] == (key, caption)
