import copy
from ble_inventory.engine import InventoryEngine
from ble_inventory.inputs import SyntheticSource


def test_target_quality_does_not_implicitly_enable_scanner_weighting(config, monkeypatch):
    import ble_inventory.engine as module
    actual = module.solve_quality
    captured = []
    def record(points, distances, sigmas, *args, **kwargs):
        captured.append(list(sigmas))
        return actual(points, distances, sigmas, *args, **kwargs)
    monkeypatch.setattr(module, 'solve_quality', record)
    cfg = copy.deepcopy(config)
    cfg['localization_quality'] = {'enabled': True, 'target_quality': True, 'age_weighting': True}
    batch, _ = SyntheticSource(cfg, noise_db=0).sample(1000)
    InventoryEngine(cfg).ingest(batch)
    assert captured and captured[0] == [1.0]*len(captured[0])
