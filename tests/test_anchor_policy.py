import copy
import math
import pytest
from ble_inventory.anchor_policy import positioning_anchor_ids
from ble_inventory.config import normalize_config
from ble_inventory.engine import InventoryEngine
from ble_inventory.inputs import SyntheticSource
from ble_inventory.site_settings import editable_view, prepare_edit


def test_default_preserves_all_anchors(config):
    assert positioning_anchor_ids(config) == frozenset(d["id"] for d in config["devices"] if d["role"] == "anchor")


@pytest.mark.parametrize("value", [0, 1, "false", None])
def test_flag_requires_boolean(config, value):
    config["devices"][0]["positioning_enabled"] = value
    with pytest.raises(ValueError, match="boolean"):
        normalize_config(config)


def test_flag_rejects_target(config):
    next(d for d in config["devices"] if d["role"] == "target")["positioning_enabled"] = False
    with pytest.raises(ValueError, match="Anchor"):
        normalize_config(config)


def test_cannot_disable_below_three(config):
    for d in config["devices"][:2]:
        d["positioning_enabled"] = False
    with pytest.raises(ValueError, match="three"):
        normalize_config(config)


def test_rejects_collinear_selected_geometry(config):
    anchors = [d for d in config["devices"] if d["role"] == "anchor"]
    for i, d in enumerate(anchors):
        d["positioning_enabled"] = i < 3
        d["position"] = [i, 0, 1] if i < 3 else [0, 4, 1]
    with pytest.raises(ValueError, match="collinear"):
        normalize_config(config)


def test_disabled_anchor_still_received_and_inventory_preserved(config):
    config["devices"][0]["positioning_enabled"] = False
    config = normalize_config(config)
    full = InventoryEngine(config)
    control = InventoryEngine(copy.deepcopy(config))
    source = SyntheticSource(config, noise_db=0)
    for seq in range(5):
        batch, _ = source.sample(100 + seq)
        full.ingest(batch)
        filtered = copy.deepcopy(batch)
        filtered["observations"] = [r for r in filtered["observations"] if r["device_id"] != "A01"]
        control.ingest(filtered)
    state = full.snapshot(104)
    disabled = next(d for d in state["devices"] if d["id"] == "A01")
    assert disabled["visible"] and disabled["positioning_enabled"] is False
    assert disabled["rssi_dbm"] is not None and disabled["position"] is not None
    assert state["counts"]["inventoried"] == 2 and state["counts"]["visible"] == 2
    assert "A01" not in state["scanner"]["positioning_anchor_ids"]
    assert state["scanner"]["quality"] == control.scanner["quality"]
    for key in ("x_m", "y_m"):
        assert math.isclose(state["scanner"]["position"][key], control.scanner["position"][key], abs_tol=1e-12)


def test_settings_edit_preserves_solver_flag(config):
    config["devices"][0]["positioning_enabled"] = False
    candidate, _ = prepare_edit(config, editable_view(config))
    assert candidate["devices"][0]["positioning_enabled"] is False
