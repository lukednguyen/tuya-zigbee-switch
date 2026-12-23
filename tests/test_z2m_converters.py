"""Every board must resolve to its own Zigbee2MQTT definition."""

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
GENERATOR = ROOT / "helper_scripts" / "make_z2m_custom_converters.py"


def generate(db_file, *flags):
    return subprocess.run(
        [sys.executable, str(GENERATOR), str(db_file), *flags],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def parse_definitions(js):
    body = js.split("const definitions = [", 1)[1].split("\n];", 1)[0]
    definitions = []
    for block in re.split(r"\n    \{\n(?=        zigbeeModel: \[)", body)[1:]:
        head, behaviour = block.split('\n        model: "', 1)
        definitions.append(
            {
                "zigbee_models": re.findall(r'^            "([^"]*)",$', head, re.M),
                "fingerprints": re.findall(
                    r'modelID: "([^"]*)", manufacturerName: "([^"]*)"', head
                ),
                "behaviour": behaviour.rstrip(),
            }
        )
    return definitions


def build_lookup(definitions):
    """Index like zigbee-herdsman-converters: lowercased keys, later ones first."""
    lookup = {}
    for definition in definitions:
        model_ids = [model_id for model_id, _ in definition["fingerprints"]]
        for model_id in model_ids + definition["zigbee_models"]:
            candidates = lookup.setdefault(model_id.lower(), [])
            if not any(candidate is definition for candidate in candidates):
                candidates.insert(0, definition)
    return lookup


def find_definition(lookup, model_id, manufacturer):
    candidates = lookup.get(model_id.lower(), [])
    if len(candidates) == 1 and candidates[0]["zigbee_models"]:
        return candidates[0]
    for definition in candidates:
        if (model_id, manufacturer) in definition["fingerprints"]:
            return definition
    for definition in candidates:
        if model_id in definition["zigbee_models"]:
            return definition
    return None


@pytest.mark.parametrize("flags", [(), ("--z2m-v1",)], ids=["z2m_v2", "z2m_v1"])
def test_every_board_gets_its_own_definition(flags):
    db = yaml.safe_load((ROOT / "device_db.yaml").read_text())
    boards = {name: dev for name, dev in db.items() if dev.get("build", True)}
    result = generate(ROOT / "device_db.yaml", *flags)
    assert result.returncode == 0, result.stderr
    definitions = parse_definitions(result.stdout)
    assert len(definitions) == len(boards)
    lookup = build_lookup(definitions)

    wrong = []
    for (board, device), own in zip(boards.items(), definitions):
        manufacturer, model_id = device["config_str"].split(";")[:2]
        for name in [manufacturer] + (device.get("old_manufacturer_names") or []):
            for model in [model_id] + (device.get("old_zb_models") or []):
                found = find_definition(lookup, model, name)
                if found is None or found["behaviour"] != own["behaviour"]:
                    wrong.append(f"{board}: {name};{model}")
    assert wrong == []


@pytest.mark.parametrize(
    "second_config, accepted",
    [
        ("maker;MODEL;SA0u;RB1;", True),
        ("maker;MODEL;SA0u;RB1;LB2;", False),
    ],
    ids=["identical", "different"],
)
def test_same_names_require_same_definition(tmp_path, second_config, accepted):
    db = {
        "BOARD_A": {"config_str": "maker;MODEL;SA0u;RB1;", "stock_converter_model": "X"},
        "BOARD_B": {"config_str": second_config, "stock_converter_model": "X"},
    }
    db_file = tmp_path / "db.yaml"
    db_file.write_text(yaml.safe_dump(db))
    result = generate(db_file)
    assert (result.returncode == 0) is accepted, result.stderr
    if not accepted:
        assert "BOARD_A" in result.stderr and "BOARD_B" in result.stderr
