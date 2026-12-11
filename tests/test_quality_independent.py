"""Independent verification tests for ble_inventory.quality and engine integration (AG-006).

All geometry fixtures and fault-injection streams constructed in this module are
purely synthetic mathematical data (``source == "simulation"``) and MUST NEVER
be presented as physical BLE measurements, Gazebo outputs, or unseen holdout
results for the planned six-anchor layout.
"""
from __future__ import annotations

import copy
import inspect
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from ble_inventory.config import load_config
from ble_inventory.contracts import BATCH_KEYS, validate_batch
from ble_inventory.engine import InventoryEngine
from ble_inventory.inputs import SyntheticSource
from ble_inventory.positioning import multilaterate
from ble_inventory.quality import (
    PositionTracker,
    geometry_score,
    range_sigma,
    solve_quality,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_OBSERVATIONS = REPO_ROOT / "tests" / "fixtures" / "observations.jsonl"
FIXTURE_TRUTH = REPO_ROOT / "tests" / "fixtures" / "truth.jsonl"
EXAMPLE_CONFIG_PATH = REPO_ROOT / "config" / "site.example.json"

# Purely synthetic 6-anchor room geometry (10 m x 8 m, z = 1.2 m).
# Not physical coordinates and not derived from previous 4-anchor physical RSSI.
SYNTHETIC_SIX_ANCHORS: dict[str, list[float]] = {
    "A01": [0.0, 0.0, 1.2],
    "A02": [10.0, 0.0, 1.2],
    "A03": [10.0, 8.0, 1.2],
    "A04": [0.0, 8.0, 1.2],
    "A05": [5.0, 0.0, 1.2],
    "A06": [5.0, 8.0, 1.2],
}

SYNTHETIC_TARGETS: dict[str, list[float]] = {
    "T01": [3.2, 3.4, 1.2],
    "T02": [6.8, 4.6, 1.2],
}

# Smooth closed-loop synthetic patrol waypoints (16 points around an ellipse,
# consecutive step ~1.1 m including wrap-around, ample 2D baseline for Target stage).
SYNTHETIC_WAYPOINTS: list[tuple[float, float]] = [
    (
        round(5.0 + 3.2 * math.cos(2.0 * math.pi * k / 16.0), 4),
        round(4.0 + 2.4 * math.sin(2.0 * math.pi * k / 16.0), 4),
    )
    for k in range(16)
]

QUALITY_FLAG_NAMES = (
    "weighting",
    "age_weighting",
    "consensus",
    "tracking",
    "target_quality",
)


def _independent_log_distance_rssi(
    distance_m: float,
    rssi_at_1m_dbm: float = -59.0,
    path_loss_exponent: float = 2.0,
) -> float:
    """Independent forward log-distance RSSI model (synthetic test helper)."""
    return rssi_at_1m_dbm - 10.0 * path_loss_exponent * math.log10(distance_m)


def _load_fixture_batches() -> list[dict[str, Any]]:
    lines = FIXTURE_OBSERVATIONS.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def _make_synthetic_six_anchor_config(
    *,
    localization_quality: dict[str, Any] | None = None,
    filter_alpha: float = 0.65,
    median_window: int = 3,
    anchor_ttl_s: float = 3.0,
    stale_after_s: float = 10.0,
) -> dict[str, Any]:
    cfg: dict[str, Any] = {
        "schema_version": "1.0",
        "site_id": "synthetic-quality-test",
        "label": "Synthetic 6-anchor quality verification (not physical)",
        "configuration_status": "synthetic-test",
        "frame_id": "room-local",
        "bounds_m": [0.0, 0.0, 10.0, 8.0],
        "scanner_id": "RPi01",
        "scanner_height_m": 1.2,
        "path_loss_exponent": 2.0,
        "rssi_at_1m_dbm": -59.0,
        "filter_alpha": filter_alpha,
        "median_window": median_window,
        "anchor_ttl_s": anchor_ttl_s,
        "stale_after_s": stale_after_s,
        "publish_interval_s": 1.0,
        "target_window_s": 120.0,
        "target_min_samples": 6,
        "target_min_baseline_m": 1.5,
        "max_residual_m": 2.5,
        "georeference": None,
        "devices": [
            {"id": aid, "role": "anchor", "position": list(pos)}
            for aid, pos in SYNTHETIC_SIX_ANCHORS.items()
        ]
        + [
            {"id": tid, "role": "target", "height_m": pos[2]}
            for tid, pos in SYNTHETIC_TARGETS.items()
        ],
    }
    if localization_quality is not None:
        cfg["localization_quality"] = copy.deepcopy(localization_quality)
    return cfg


def _build_synthetic_batch(
    *,
    timestamp: float,
    sequence: int,
    scanner_xyz: tuple[float, float, float],
    anchor_ids: tuple[str, ...] = ("A01", "A02", "A03", "A04", "A05", "A06"),
    target_ids: tuple[str, ...] = ("T01", "T02"),
    range_overrides: dict[str, float] | None = None,
    source: str = "simulation",
) -> dict[str, Any]:
    """Build a schema-valid synthetic observation batch without any embedded truth."""
    overrides = range_overrides or {}
    observations: list[dict[str, Any]] = []
    for aid in anchor_ids:
        dist = overrides.get(aid, math.dist(scanner_xyz, SYNTHETIC_SIX_ANCHORS[aid]))
        observations.append(
            {
                "device_id": aid,
                "rssi_dbm": round(_independent_log_distance_rssi(dist), 4),
                "rssi_at_1m_dbm": -59.0,
            }
        )
    for tid in target_ids:
        dist = overrides.get(tid, math.dist(scanner_xyz, SYNTHETIC_TARGETS[tid]))
        observations.append(
            {
                "device_id": tid,
                "rssi_dbm": round(_independent_log_distance_rssi(dist), 4),
                "rssi_at_1m_dbm": -59.0,
            }
        )
    batch = {
        "schema_version": "1.0",
        "timestamp": timestamp,
        "source": source,
        "scanner_id": "RPi01",
        "sequence": sequence,
        "scanner_height_m": scanner_xyz[2],
        "observations": observations,
    }
    validate_batch(batch)
    return batch


def _flag_config(enabled: bool, **overrides: bool) -> dict[str, Any]:
    cfg: dict[str, Any] = {"enabled": enabled}
    for name in QUALITY_FLAG_NAMES:
        cfg[name] = overrides.get(name, False)
    return cfg


# ---------------------------------------------------------------------------
# 1. range_sigma: independent hand-calculated propagation, floor, & validation
# ---------------------------------------------------------------------------


def test_range_sigma_hand_calculated_first_order_propagation_and_height():
    """Verify first-order range error propagation and height amplification against hand calculations."""
    # Hand calculation for d=10 m, n=2, sigma_r=2 dB, height_diff=0:
    # sigma_d = (ln(10) / (10 * n)) * d * sigma_r = (ln(10) / 20) * 10 * 2 = ln(10).
    expected_zero_height = math.log(10.0)

    # With tiny positive floor, both max(sigma_rho, floor) and hypot(sigma_rho, floor)
    # agree with the pure first-order analytical value to high precision.
    pure = range_sigma(10.0, 2.0, 2.0, height_difference_m=0.0, floor_m=1e-9)
    assert isinstance(pure, float)
    assert math.isfinite(pure)
    assert pure == pytest.approx(expected_zero_height, rel=1e-6)

    # With default floor_m=0.75, result must lie between max(sigma_rho, floor)
    # and quadrature hypot(sigma_rho, floor).
    default_floor = range_sigma(10.0, 2.0, 2.0)
    assert isinstance(default_floor, float)
    assert default_floor >= max(expected_zero_height, 0.75) - 1e-9
    assert default_floor <= math.hypot(expected_zero_height, 0.75) + 1e-9

    # Fixed-height 3-4-5 triangle: d=5 m, height_diff=3 m -> rho=4 m, d/rho=1.25.
    # sigma_d = (ln(10) / 20) * 5 * 2 = 0.5 * ln(10); sigma_rho = 1.25 * 0.5 * ln(10) = 0.625 * ln(10).
    expected_height = 0.625 * math.log(10.0)
    pos_h = range_sigma(5.0, 2.0, 2.0, height_difference_m=3.0, floor_m=1e-9)
    neg_h = range_sigma(5.0, 2.0, 2.0, height_difference_m=-3.0, floor_m=1e-9)
    assert pos_h == pytest.approx(expected_height, rel=1e-6)
    assert neg_h == pytest.approx(pos_h, rel=1e-12)

    # Near-degenerate slant distance (d=5.0, |dh|=4.9 -> rho=sqrt(0.99)) amplifies uncertainty strongly.
    flat = range_sigma(5.0, 2.0, 2.0, height_difference_m=0.0, floor_m=0.75)
    steep = range_sigma(5.0, 2.0, 2.0, height_difference_m=4.9, floor_m=0.75)
    assert steep > flat * 3.5

    # Zero RSSI sigma hits the positive floor exactly under either max or quadrature floor.
    assert range_sigma(10.0, 0.0, 2.0) == pytest.approx(0.75, rel=1e-9)
    assert range_sigma(10.0, 0.0, 2.0, height_difference_m=3.0, floor_m=1.25) == pytest.approx(
        1.25, rel=1e-9
    )

    # Monotonicity: larger distance or RSSI sigma increases sigma; larger path-loss exponent reduces it.
    assert range_sigma(12.0, 2.0, 2.0) > range_sigma(4.0, 2.0, 2.0)
    assert range_sigma(8.0, 3.0, 2.0) > range_sigma(8.0, 1.0, 2.0)
    assert range_sigma(8.0, 2.0, 3.0) < range_sigma(8.0, 2.0, 1.5)


@pytest.mark.parametrize(
    ("distance_m", "rssi_sigma_db", "exponent", "height_diff", "floor_m"),
    [
        (0.0, 1.0, 2.0, 0.0, 0.75),
        (-2.0, 1.0, 2.0, 0.0, 0.75),
        (math.nan, 1.0, 2.0, 0.0, 0.75),
        (math.inf, 1.0, 2.0, 0.0, 0.75),
        (5.0, -0.1, 2.0, 0.0, 0.75),
        (5.0, math.nan, 2.0, 0.0, 0.75),
        (5.0, math.inf, 2.0, 0.0, 0.75),
        (5.0, 1.0, 0.0, 0.0, 0.75),
        (5.0, 1.0, -2.0, 0.0, 0.75),
        (5.0, 1.0, math.nan, 0.0, 0.75),
        (5.0, 1.0, math.inf, 0.0, 0.75),
        (5.0, 1.0, 2.0, math.nan, 0.75),
        (5.0, 1.0, 2.0, math.inf, 0.75),
        (5.0, 1.0, 2.0, 0.0, 0.0),
        (5.0, 1.0, 2.0, 0.0, -0.5),
        (5.0, 1.0, 2.0, 0.0, math.nan),
        (5.0, 1.0, 2.0, 0.0, math.inf),
        # Must strictly satisfy distance_m > |height_difference_m|.
        (3.0, 1.0, 2.0, 3.0, 0.75),
        (3.0, 1.0, 2.0, -3.0, 0.75),
        (2.5, 1.0, 2.0, 3.0, 0.75),
        (2.5, 1.0, 2.0, -3.0, 0.75),
    ],
)
def test_range_sigma_rejects_invalid_inputs(
    distance_m, rssi_sigma_db, exponent, height_diff, floor_m
):
    with pytest.raises(ValueError):
        range_sigma(
            distance_m,
            rssi_sigma_db,
            exponent,
            height_difference_m=height_diff,
            floor_m=floor_m,
        )


# ---------------------------------------------------------------------------
# 2. solve_quality: exact geometry, weighting, age weighting, consensus, errors
# ---------------------------------------------------------------------------


def test_solve_quality_exact_geometry_fields_and_covariance_proxy():
    """Exact synthetic geometry recovers known coordinates and returns complete quality metadata."""
    # Contract check: solve_quality never accepts a ground-truth parameter.
    sig = inspect.signature(solve_quality)
    assert not any("truth" in name.lower() for name in sig.parameters)

    anchors = [(0.0, 0.0), (10.0, 0.0), (10.0, 8.0), (0.0, 8.0)]
    true_xy = (3.2, 4.7)
    distances = [math.dist(p, true_xy) for p in anchors]

    res_small = solve_quality(
        anchors,
        distances,
        sigmas=[0.5, 0.8, 1.2, 0.6],
        age_weights=[1.0, 0.9, 0.7, 0.85],
        consensus=False,
    )
    res_large = solve_quality(
        anchors,
        distances,
        sigmas=[1.5, 2.4, 3.6, 1.8],
        age_weights=[1.0, 0.9, 0.7, 0.85],
        consensus=False,
    )

    required_keys = {
        "x_m",
        "y_m",
        "residual_m",
        "samples",
        "geometry_condition",
        "covariance_m2",
        "selected_indices",
        "excluded_indices",
        "all_residual_m",
        "link_weights",
    }
    assert required_keys <= set(res_small.keys())
    assert (res_small["x_m"], res_small["y_m"]) == pytest.approx(true_xy, abs=1e-5)
    assert res_small["residual_m"] == pytest.approx(0.0, abs=1e-5)
    assert res_small["all_residual_m"] == pytest.approx(0.0, abs=1e-5)
    assert res_small["samples"] == 4
    assert list(res_small["selected_indices"]) == [0, 1, 2, 3]
    assert list(res_small["excluded_indices"]) == []
    assert math.isfinite(res_small["geometry_condition"]) and res_small["geometry_condition"] >= 1.0

    weights = np.asarray(res_small["link_weights"], dtype=float)
    assert weights.shape == (4,)
    assert np.isfinite(weights).all() and np.all(weights > 0.0)
    # Link 0 has smaller sigma and higher age_weight than link 2, so its weight must be higher.
    assert weights[0] > weights[2]

    # Local 2x2 covariance proxy (not a calibrated confidence interval): symmetric PSD, scales with sigma.
    cov_small = np.asarray(res_small["covariance_m2"], dtype=float)
    cov_large = np.asarray(res_large["covariance_m2"], dtype=float)
    assert cov_small.shape == (2, 2)
    assert np.isfinite(cov_small).all()
    assert np.allclose(cov_small, cov_small.T, atol=1e-6)
    eigvals = np.linalg.eigvalsh(cov_small)
    assert np.all(eigvals >= -1e-9)
    assert np.trace(cov_large) > np.trace(cov_small)


def test_solve_quality_weighted_and_age_weighted_beat_uniform_on_low_trust_outlier():
    """Down-weighting a known low-trust or stale corrupted link lowers error vs uniform weighting."""
    anchors = [(0.0, 0.0), (10.0, 0.0), (10.0, 8.0), (0.0, 8.0)]
    true_xy = (5.0, 4.0)
    distances = [math.dist(p, true_xy) for p in anchors]
    # Perturb anchor 0 by +1.4 m (below legacy 1.5 m Huber cutoff so uniform weighting feels full bias).
    distances[0] += 1.4

    uniform = solve_quality(anchors, distances, sigmas=[1.0, 1.0, 1.0, 1.0], consensus=False)
    legacy = multilaterate(anchors, distances)
    weighted = solve_quality(anchors, distances, sigmas=[12.0, 0.5, 0.5, 0.5], consensus=False)
    age_weighted = solve_quality(
        anchors,
        distances,
        sigmas=[0.8, 0.8, 0.8, 0.8],
        age_weights=[0.02, 1.0, 1.0, 1.0],
        consensus=False,
    )

    err_uniform = math.dist((uniform["x_m"], uniform["y_m"]), true_xy)
    err_legacy = math.dist((legacy["x_m"], legacy["y_m"]), true_xy)
    err_weighted = math.dist((weighted["x_m"], weighted["y_m"]), true_xy)
    err_age = math.dist((age_weighted["x_m"], age_weighted["y_m"]), true_xy)

    assert err_uniform > 0.3
    assert err_legacy > 0.3
    assert err_weighted < err_uniform * 0.25
    assert err_weighted < err_legacy * 0.25
    assert err_age < err_uniform * 0.35

    w_sigma = np.asarray(weighted["link_weights"], dtype=float)
    w_age = np.asarray(age_weighted["link_weights"], dtype=float)
    assert w_sigma[0] < float(np.min(w_sigma[1:]))
    assert w_age[0] < float(np.min(w_age[1:]))


def test_solve_quality_consensus_excludes_single_outlier_with_five_or_six_anchors():
    """With 5 or 6 anchors, consensus excludes one glaring outlier while keeping >=4 supporting links."""
    anchors6 = [
        (0.0, 0.0),
        (10.0, 0.0),
        (10.0, 8.0),
        (0.0, 8.0),
        (5.0, 0.0),
        (5.0, 8.0),
    ]
    true_xy = (4.2, 3.6)
    exact6 = [math.dist(p, true_xy) for p in anchors6]
    sigmas6 = [0.75] * 6

    # Clean 6-anchor case: no significant anomaly -> no exclusion.
    clean = solve_quality(anchors6, exact6, sigmas6, consensus=True)
    assert list(clean["excluded_indices"]) == []
    assert sorted(clean["selected_indices"]) == [0, 1, 2, 3, 4, 5]
    assert clean["samples"] == 6

    # 6-anchor with one glaring +8.0 m outlier on index 5.
    corrupted6 = list(exact6)
    corrupted6[5] += 8.0
    no_cons = solve_quality(anchors6, corrupted6, sigmas6, consensus=False)
    cons6 = solve_quality(anchors6, corrupted6, sigmas6, consensus=True)

    assert list(cons6["excluded_indices"]) == [5]
    assert sorted(cons6["selected_indices"]) == [0, 1, 2, 3, 4]
    assert cons6["samples"] == 5
    err_cons6 = math.dist((cons6["x_m"], cons6["y_m"]), true_xy)
    err_no_cons = math.dist((no_cons["x_m"], no_cons["y_m"]), true_xy)
    assert err_cons6 < 1e-3
    assert err_cons6 < err_no_cons
    assert cons6["residual_m"] < 1e-3
    assert cons6["all_residual_m"] > cons6["residual_m"] + 1.5
    assert len(cons6["link_weights"]) in (6, 5)

    # 5-anchor with 4 consistent supporting anchors and 1 glaring +8.0 m outlier on index 4.
    anchors5 = anchors6[:5]
    corrupted5 = [math.dist(p, true_xy) for p in anchors5]
    corrupted5[4] += 8.0
    cons5 = solve_quality(anchors5, corrupted5, [0.75] * 5, consensus=True)
    assert list(cons5["excluded_indices"]) == [4]
    assert sorted(cons5["selected_indices"]) == [0, 1, 2, 3]
    assert cons5["samples"] == 4
    assert math.dist((cons5["x_m"], cons5["y_m"]), true_xy) < 1e-3


def test_solve_quality_consensus_guards_four_anchors_multi_outliers_and_collinear_subset():
    """Consensus never drops below 4 supports, never excludes with 4 anchors, and avoids degenerate subsets."""
    # 1. Exactly 4 anchors: even with a huge outlier, must NOT drop to 3 anchors to fake low residual.
    anchors4 = [(0.0, 0.0), (10.0, 0.0), (10.0, 8.0), (0.0, 8.0)]
    true_xy = (4.2, 3.6)
    corrupted4 = [math.dist(p, true_xy) for p in anchors4]
    corrupted4[3] += 8.0
    res4 = solve_quality(anchors4, corrupted4, [0.75] * 4, consensus=True)
    assert list(res4["excluded_indices"]) == []
    assert sorted(res4["selected_indices"]) == [0, 1, 2, 3]
    assert res4["samples"] == 4

    # 2. Six anchors with TWO large outliers: consensus may exclude at most 1 anchor (never 2+).
    anchors6 = [
        (0.0, 0.0),
        (10.0, 0.0),
        (10.0, 8.0),
        (0.0, 8.0),
        (5.0, 0.0),
        (5.0, 8.0),
    ]
    two_bad = [math.dist(p, true_xy) for p in anchors6]
    two_bad[4] += 8.0
    two_bad[5] += 9.0
    res_two = solve_quality(anchors6, two_bad, [0.75] * 6, consensus=True)
    assert len(res_two["excluded_indices"]) <= 1
    assert len(res_two["selected_indices"]) >= 5
    assert res_two["samples"] == len(res_two["selected_indices"])

    # 3. Five anchors where 4 lie on y=0 and only index 4 breaks collinearity:
    # must NOT exclude index 4 into a collinear 4-point subset.
    anchors_col_risk = [(0.0, 0.0), (3.0, 0.0), (6.0, 0.0), (9.0, 0.0), (4.5, 5.0)]
    pt_col_risk = (4.5, 2.5)
    dists_col_risk = [math.dist(p, pt_col_risk) for p in anchors_col_risk]
    dists_col_risk[4] += 6.0
    res_col_risk = solve_quality(anchors_col_risk, dists_col_risk, [0.75] * 5, consensus=True)
    assert 4 not in res_col_risk["excluded_indices"]
    assert math.isfinite(res_col_risk["geometry_condition"])


def test_solve_quality_rejects_degenerate_and_invalid_inputs():
    """Collinear, insufficient points/baseline, and invalid sigmas/age_weights raise ValueError."""
    valid_pts = [(0.0, 0.0), (10.0, 0.0), (10.0, 8.0), (0.0, 8.0)]
    valid_dists = [math.dist(p, (5.0, 4.0)) for p in valid_pts]
    valid_sigmas = [1.0, 1.0, 1.0, 1.0]

    # Insufficient points (< 3).
    with pytest.raises(ValueError):
        solve_quality([(0.0, 0.0), (5.0, 0.0)], [3.0, 3.0], [1.0, 1.0])

    # Collinear points.
    with pytest.raises(ValueError):
        solve_quality([(0.0, 0.0), (2.0, 0.0), (4.0, 0.0), (6.0, 0.0)], [2.0, 2.0, 2.0, 2.0], valid_sigmas)

    # Insufficient movement baseline.
    tiny_pts = [(1.0, 1.0), (1.1, 1.0), (1.0, 1.1), (1.1, 1.1)]
    tiny_dists = [math.dist(p, (2.0, 2.0)) for p in tiny_pts]
    with pytest.raises(ValueError):
        solve_quality(tiny_pts, tiny_dists, valid_sigmas, min_baseline_m=1.5)

    # Mismatched lengths.
    with pytest.raises(ValueError):
        solve_quality(valid_pts, valid_dists[:3], valid_sigmas)
    with pytest.raises(ValueError):
        solve_quality(valid_pts, valid_dists, valid_sigmas[:3])
    with pytest.raises(ValueError):
        solve_quality(valid_pts, valid_dists, valid_sigmas, age_weights=[1.0, 1.0, 1.0])

    # Non-positive or non-finite distances / coordinates.
    with pytest.raises(ValueError):
        solve_quality(valid_pts, [0.0, 5.0, 5.0, 5.0], valid_sigmas)
    with pytest.raises(ValueError):
        solve_quality(valid_pts, [-1.0, 5.0, 5.0, 5.0], valid_sigmas)
    with pytest.raises(ValueError):
        solve_quality(valid_pts, [math.nan, 5.0, 5.0, 5.0], valid_sigmas)
    with pytest.raises(ValueError):
        solve_quality([(math.nan, 0.0), (10.0, 0.0), (10.0, 8.0)], [5.0, 5.0, 5.0], [1.0, 1.0, 1.0])

    # Invalid sigmas (must be positive and finite).
    for bad_sigma in (0.0, -0.5, math.nan, math.inf):
        with pytest.raises(ValueError):
            solve_quality(valid_pts, valid_dists, [bad_sigma, 1.0, 1.0, 1.0])

    # Invalid age_weights (must be in (0, 1] and finite).
    for bad_age in (0.0, -0.2, 1.01, math.nan, math.inf):
        with pytest.raises(ValueError):
            solve_quality(valid_pts, valid_dists, valid_sigmas, age_weights=[bad_age, 1.0, 1.0, 1.0])


# ---------------------------------------------------------------------------
# 3. PositionTracker: init, smoothing, gate rejection, gap recapture, errors
# ---------------------------------------------------------------------------


def test_position_tracker_smoothing_rejection_and_gap_recapture():
    """Verify first acceptance, jitter damping, outlier gating, and recapture after max_gap_s."""
    tracker = PositionTracker(max_gap_s=5.0, acceleration_std=0.25, innovation_gate=16.0)

    # First measurement is always accepted directly.
    first = tracker.update((5.5, 4.6), 1000.0, variance_m2=1.0)
    assert set(first.keys()) >= {
        "accepted",
        "x_m",
        "y_m",
        "raw_x_m",
        "raw_y_m",
        "reinitialized",
        "reason",
    }
    assert first["accepted"] is True
    assert isinstance(first["reinitialized"], bool)
    assert isinstance(first["reason"], str)
    assert (first["x_m"], first["y_m"]) == pytest.approx((5.5, 4.6), abs=1e-9)
    assert (first["raw_x_m"], first["raw_y_m"]) == pytest.approx((5.5, 4.6), abs=1e-9)

    # Alternating zero-mean synthetic jitter around (5.0, 5.0): filtered RMS must be lower than raw RMS.
    raw_errors: list[float] = []
    filtered_errors: list[float] = []
    for step in range(1, 16):
        sign = -1.0 if step % 2 == 1 else 1.0
        meas = (5.0 + 0.5 * sign, 5.0 - 0.4 * sign)
        out = tracker.update(meas, 1000.0 + step, variance_m2=1.0)
        assert out["accepted"] is True
        assert out["reinitialized"] is False
        assert (out["raw_x_m"], out["raw_y_m"]) == pytest.approx(meas, abs=1e-9)
        if step >= 3:
            raw_errors.append(math.dist(meas, (5.0, 5.0)))
            filtered_errors.append(math.dist((out["x_m"], out["y_m"]), (5.0, 5.0)))

    raw_rms = math.sqrt(sum(e * e for e in raw_errors) / len(raw_errors))
    filt_rms = math.sqrt(sum(e * e for e in filtered_errors) / len(filtered_errors))
    assert filt_rms < raw_rms

    # Huge sudden jump at t=1016.0 must be rejected by innovation gate without dragging filtered state.
    jump = tracker.update((55.0, 55.0), 1016.0, variance_m2=0.5)
    assert jump["accepted"] is False
    assert jump["reinitialized"] is False
    assert (jump["raw_x_m"], jump["raw_y_m"]) == pytest.approx((55.0, 55.0), abs=1e-9)
    assert isinstance(jump["reason"], str) and len(jump["reason"].strip()) > 0
    assert math.dist((jump["x_m"], jump["y_m"]), (5.0, 5.0)) < 3.0

    # Normal measurement right after a rejected jump is still accepted.
    recovery_normal = tracker.update((5.1, 4.9), 1017.0, variance_m2=1.0)
    assert recovery_normal["accepted"] is True
    assert recovery_normal["reinitialized"] is False

    # Long outage exceeding max_gap_s=5.0 resets tracker and recaptures a distant true position.
    recap = tracker.update((40.0, 35.0), 1024.0, variance_m2=1.0)
    assert recap["accepted"] is True
    assert recap["reinitialized"] is True
    assert (recap["x_m"], recap["y_m"]) == pytest.approx((40.0, 35.0), abs=1e-6)
    assert (recap["raw_x_m"], recap["raw_y_m"]) == pytest.approx((40.0, 35.0), abs=1e-9)

    # Subsequent measurement near the recaptured position continues smoothly without reinitializing.
    follow = tracker.update((40.2, 35.1), 1025.0, variance_m2=1.0)
    assert follow["accepted"] is True
    assert follow["reinitialized"] is False
    assert math.dist((follow["x_m"], follow["y_m"]), (40.0, 35.0)) < 1.0


def test_position_tracker_enforces_strict_timestamps_and_valid_inputs():
    """Invalid constructor parameters, duplicate/backward timestamps, and bad values raise ValueError."""
    for bad_kwargs in (
        {"max_gap_s": 0.0},
        {"max_gap_s": -2.0},
        {"max_gap_s": math.nan},
        {"max_gap_s": math.inf},
        {"acceleration_std": -1.0},
        {"acceleration_std": math.nan},
        {"acceleration_std": math.inf},
        {"innovation_gate": 0.0},
        {"innovation_gate": -4.0},
        {"innovation_gate": math.nan},
        {"innovation_gate": math.inf},
    ):
        with pytest.raises(ValueError):
            PositionTracker(**bad_kwargs)

    tracker = PositionTracker()
    tracker.update((1.0, 2.0), 2000.0, variance_m2=1.0)

    # Strictly increasing timestamps required (duplicate and out-of-order both rejected).
    with pytest.raises(ValueError):
        tracker.update((1.1, 2.0), 2000.0, variance_m2=1.0)
    with pytest.raises(ValueError):
        tracker.update((1.1, 2.0), 1999.5, variance_m2=1.0)

    # Non-finite or malformed xy / timestamp / variance_m2 rejected.
    for bad_xy in ((math.nan, 2.0), (1.0, math.inf), (1.0,), (1.0, 2.0, 3.0)):
        with pytest.raises(ValueError):
            tracker.update(bad_xy, 2001.0, variance_m2=1.0)

    for bad_ts in (math.nan, math.inf, -math.inf):
        with pytest.raises(ValueError):
            tracker.update((1.0, 2.0), bad_ts, variance_m2=1.0)

    for bad_var in (0.0, -1.0, math.nan, math.inf):
        with pytest.raises(ValueError):
            tracker.update((1.0, 2.0), 2001.0, variance_m2=bad_var)


# ---------------------------------------------------------------------------
# 4. geometry_score: hand-calculated 2D range GDOP, surrounding vs one-sided
# ---------------------------------------------------------------------------


def test_geometry_score_hand_calculated_and_layout_comparison():
    """Compare 2D equal-variance range geometry_score against closed-form GDOP and layout geometry."""
    # Square centered at (5, 5): G^T G = 2 I_2 -> tr((G^T G)^-1) = 1.0 -> GDOP = 1.0.
    square = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
    assert geometry_score(square, (5.0, 5.0)) == pytest.approx(1.0, rel=1e-6)

    # 8 x 6 rectangle centered at (4, 3): 3-4-5 triangles -> G^T G = diag(64/25, 36/25) -> GDOP = 25/24.
    rect = [(0.0, 0.0), (8.0, 0.0), (8.0, 6.0), (0.0, 6.0)]
    assert geometry_score(rect, (4.0, 3.0)) == pytest.approx(25.0 / 24.0, rel=1e-6)

    # Regular hexagon of radius 6 centered at (3, 3): G^T G = 3 I_2 -> GDOP = sqrt(2/3).
    hexagon = [
        (3.0 + 6.0 * math.cos(k * math.pi / 3.0), 3.0 + 6.0 * math.sin(k * math.pi / 3.0))
        for k in range(6)
    ]
    hex_score = geometry_score(hexagon, (3.0, 3.0))
    assert hex_score == pytest.approx(math.sqrt(2.0 / 3.0), rel=1e-6)
    assert hex_score < 1.0

    # Surrounding 6-anchor geometry must score far better (lower) than one-sided near-collinear anchors.
    one_sided = [
        (4.0, 0.0),
        (4.4, 0.02),
        (4.8, 0.0),
        (5.2, 0.02),
        (5.6, 0.0),
        (6.0, 0.02),
    ]
    surrounding_score = geometry_score(
        [(0.0, 0.0), (10.0, 0.0), (10.0, 8.0), (0.0, 8.0), (5.0, 0.0), (5.0, 8.0)],
        (5.0, 4.0),
    )
    one_sided_score = geometry_score(one_sided, (5.0, 10.0))
    assert math.isfinite(surrounding_score) and math.isfinite(one_sided_score)
    assert surrounding_score < one_sided_score * 0.25


def test_geometry_score_degenerate_returns_inf_and_invalid_raises_value_error():
    """Degenerate sightlines return +inf; non-finite or malformed inputs raise ValueError."""
    # All anchors and point on one line -> rank-1 G^T G -> +inf.
    collinear_score = geometry_score([(0.0, 0.0), (3.0, 0.0), (6.0, 0.0)], (10.0, 0.0))
    assert math.isinf(collinear_score) and collinear_score > 0

    # All anchors coincident at one point -> rank-1 G^T G -> +inf.
    coincident_anchors_score = geometry_score([(2.0, 2.0), (2.0, 2.0), (2.0, 2.0)], (5.0, 6.0))
    assert math.isinf(coincident_anchors_score) and coincident_anchors_score > 0

    # Point coincident with an anchor -> undefined unit sightline -> +inf.
    on_anchor_score = geometry_score([(0.0, 0.0), (10.0, 0.0), (5.0, 10.0)], (0.0, 0.0))
    assert math.isinf(on_anchor_score) and on_anchor_score > 0

    # Non-finite or wrong-shape inputs raise ValueError.
    with pytest.raises(ValueError):
        geometry_score([(math.nan, 0.0), (10.0, 0.0), (5.0, 10.0)], (5.0, 3.0))
    with pytest.raises(ValueError):
        geometry_score([(0.0, 0.0), (10.0, 0.0), (5.0, 10.0)], (math.inf, 3.0))
    with pytest.raises(ValueError):
        geometry_score([(0.0, 0.0, 1.0), (10.0, 0.0, 1.0), (5.0, 10.0, 1.0)], (5.0, 3.0))
    with pytest.raises(ValueError):
        geometry_score([(0.0, 0.0), (10.0, 0.0), (5.0, 10.0)], (5.0, 3.0, 1.0))


# ---------------------------------------------------------------------------
# 5. InventoryEngine localization_quality config: equivalence & safety invariants
# ---------------------------------------------------------------------------


def _run_fixture_engine(cfg: dict[str, Any], batches: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    engine = InventoryEngine(copy.deepcopy(cfg))
    frames: list[dict[str, Any]] = []
    for batch in batches:
        assert engine.ingest(copy.deepcopy(batch)) is True
        frames.append(engine.snapshot(now=batch["timestamp"]))
    stale_time = batches[-1]["timestamp"] + cfg["stale_after_s"] + 5.0
    stale_frame = engine.snapshot(now=stale_time)
    return frames, stale_frame


def _canonical_snapshot(snap: dict[str, Any]) -> dict[str, Any]:
    """Strip ephemeral run_id/started_at/site config differences to compare numerical state & counts."""
    return {
        "source": snap["source"],
        "active": snap["active"],
        "last_observation_at": snap["last_observation_at"],
        "counts": snap["counts"],
        "scanner": snap["scanner"],
        "devices": snap["devices"],
        "trajectory": snap["trajectory"],
    }


def test_engine_default_and_explicit_disabled_quality_are_identical_on_existing_fixture():
    """Omitting localization_quality or setting enabled=False preserves exact legacy behavior on fixture."""
    base_cfg = load_config(EXAMPLE_CONFIG_PATH)
    assert "localization_quality" not in base_cfg
    batches = _load_fixture_batches()
    assert len(batches) == 90
    assert all(b["source"] == "simulation" for b in batches)

    cfg_omitted = copy.deepcopy(base_cfg)
    cfg_disabled = {**copy.deepcopy(base_cfg), "localization_quality": {"enabled": False}}
    cfg_disabled_all_flags = {
        **copy.deepcopy(base_cfg),
        "localization_quality": _flag_config(
            False,
            weighting=True,
            age_weighting=True,
            consensus=True,
            tracking=True,
            target_quality=True,
        ),
    }

    frames_omitted, stale_omitted = _run_fixture_engine(cfg_omitted, batches)
    frames_disabled, stale_disabled = _run_fixture_engine(cfg_disabled, batches)
    frames_disabled_flags, stale_disabled_flags = _run_fixture_engine(cfg_disabled_all_flags, batches)

    for idx in range(len(batches)):
        ref = _canonical_snapshot(frames_omitted[idx])
        assert _canonical_snapshot(frames_disabled[idx]) == ref
        assert _canonical_snapshot(frames_disabled_flags[idx]) == ref

    assert _canonical_snapshot(stale_disabled) == _canonical_snapshot(stale_omitted)
    assert _canonical_snapshot(stale_disabled_flags) == _canonical_snapshot(stale_omitted)


@pytest.mark.parametrize(
    "quality_cfg",
    [
        pytest.param(_flag_config(True), id="enabled_no_flags"),
        pytest.param(_flag_config(True, weighting=True), id="weighting_only"),
        pytest.param(_flag_config(True, age_weighting=True), id="age_weighting_only"),
        pytest.param(_flag_config(True, consensus=True), id="consensus_only"),
        pytest.param(_flag_config(True, tracking=True), id="tracking_only"),
        pytest.param(_flag_config(True, target_quality=True), id="target_quality_only"),
        pytest.param(
            _flag_config(
                True,
                weighting=True,
                age_weighting=True,
                consensus=True,
                tracking=True,
                target_quality=True,
            ),
            id="all_flags_on",
        ),
    ],
)
def test_engine_quality_flags_preserve_source_counts_truth_rejection_and_stale_behavior(quality_cfg):
    """Enabling any quality flag preserves source, inventory counts, truth rejection, and outage semantics.

    Note: This test intentionally checks safety and contract invariants rather than assuming
    every individual flag lowers real-world error in every scenario.
    """
    cfg = _make_synthetic_six_anchor_config(
        localization_quality=quality_cfg,
        filter_alpha=1.0,
        median_window=1,
        anchor_ttl_s=3.0,
        stale_after_s=10.0,
    )
    engine = InventoryEngine(cfg)

    # 1. Feed 12 synthetic batches along a curved 2D path (injecting one synthetic A06 spike at step 8).
    base_ts = 1710000000.0
    last_valid_scanner_at: float | None = None
    for idx, (x, y) in enumerate(SYNTHETIC_WAYPOINTS[:12]):
        ts = base_ts + idx
        overrides = {"A06": 25.0} if idx == 8 else None
        batch = _build_synthetic_batch(
            timestamp=ts,
            sequence=idx,
            scanner_xyz=(x, y, 1.2),
            range_overrides=overrides,
        )
        assert set(batch.keys()) <= BATCH_KEYS
        assert engine.ingest(batch) is True
        snap = engine.snapshot(now=ts)
        assert snap["source"] == "simulation"
        assert snap["counts"] == {"inventoried": 2, "visible": 2, "expected": 2}
        if snap["scanner"]["quality"] == "valid":
            pos = snap["scanner"]["position"]
            assert pos is not None
            assert math.isfinite(pos["x_m"]) and math.isfinite(pos["y_m"]) and math.isfinite(pos["residual_m"])
            last_valid_scanner_at = snap["scanner"]["position_at"]
        for dev in snap["devices"]:
            if dev["role"] == "target" and dev.get("quality") == "valid":
                pos = dev["position"]
                assert pos is not None
                assert math.isfinite(pos["x_m"]) and math.isfinite(pos["y_m"])

    assert last_valid_scanner_at is not None

    # 2. Truth fields, source mismatch, and duplicate/out-of-order observations remain strictly rejected.
    probe_batch = _build_synthetic_batch(
        timestamp=base_ts + 12.0,
        sequence=12,
        scanner_xyz=SYNTHETIC_WAYPOINTS[12] + (1.2,),
    )
    with pytest.raises(ValueError, match="truth"):
        engine.ingest({**probe_batch, "scanner_position": [1.0, 2.0]})
    with pytest.raises(ValueError, match="source"):
        engine.ingest({**probe_batch, "source": "physical"})
    with pytest.raises(ValueError, match="out-of-order"):
        engine.ingest({**probe_batch, "sequence": 11})
    with pytest.raises(ValueError, match="out-of-order"):
        engine.ingest({**probe_batch, "timestamp": base_ts + 10.0})

    # 3. Stop T02 broadcasts while continuing patrol: inventoried stays 2, visible drops to 1 after stale_after_s.
    seq = 12
    for step in range(12):
        ts = base_ts + 12.0 + step
        wp = SYNTHETIC_WAYPOINTS[(12 + step) % len(SYNTHETIC_WAYPOINTS)]
        batch = _build_synthetic_batch(
            timestamp=ts,
            sequence=seq,
            scanner_xyz=(wp[0], wp[1], 1.2),
            target_ids=("T01",),
        )
        engine.ingest(batch)
        seq += 1

    snap_after_t02_loss = engine.snapshot(now=base_ts + 23.0)
    assert snap_after_t02_loss["counts"] == {"inventoried": 2, "visible": 1, "expected": 2}
    t02_row = next(d for d in snap_after_t02_loss["devices"] if d["id"] == "T02")
    assert t02_row["quality"] == "stale"
    assert t02_row["visible"] is False

    # 4. Anchor outage (> anchor_ttl_s with only 2 anchors): scanner becomes insufficient/stale and
    # MUST NOT fabricate a newer position_at from tracker prediction alone.
    valid_pos_at_before_outage = snap_after_t02_loss["scanner"]["position_at"]
    assert valid_pos_at_before_outage is not None

    outage_ts = base_ts + 28.0  # 5 s after last full anchor batch (> anchor_ttl_s=3.0)
    outage_batch = _build_synthetic_batch(
        timestamp=outage_ts,
        sequence=seq,
        scanner_xyz=(5.0, 4.0, 1.2),
        anchor_ids=("A01", "A02"),
        target_ids=("T01",),
    )
    engine.ingest(outage_batch)
    snap_outage = engine.snapshot(now=outage_ts)
    assert snap_outage["scanner"]["quality"] in ("insufficient", "stale")
    assert snap_outage["scanner"]["position_at"] == valid_pos_at_before_outage

    # Pure future snapshot after full silence also must not advance position_at.
    snap_silent = engine.snapshot(now=outage_ts + 15.0)
    assert snap_silent["scanner"]["quality"] == "stale"
    assert snap_silent["scanner"]["position_at"] == valid_pos_at_before_outage
    assert snap_silent["counts"] == {"inventoried": 2, "visible": 0, "expected": 2}

    # 5. Starting a new run cleanly resets inventoried count and allows switching source explicitly.
    engine.start("physical")
    fresh = engine.snapshot(now=outage_ts + 16.0)
    assert fresh["source"] == "physical"
    assert fresh["counts"] == {"inventoried": 0, "visible": 0, "expected": 2}
    assert fresh["scanner"]["position"] is None
    assert fresh["scanner"]["position_at"] is None


def test_synthetic_source_and_fixture_truth_isolation():
    """Verify SyntheticSource emits no truth keys and fixture truth file remains separate from observations."""
    cfg = load_config(EXAMPLE_CONFIG_PATH)
    source = SyntheticSource(cfg, seed=1234, noise_db=0.5)
    batch, truth = source.sample(1720000000.0)
    assert batch["source"] == "simulation"
    assert set(batch.keys()) <= BATCH_KEYS
    assert "scanner" not in batch and "targets" not in batch and "truth" not in batch
    assert "scanner" in truth and "targets" in truth

    # Confirm existing fixture truth file is separate and never embedded in observations fixture.
    obs_rows = _load_fixture_batches()
    truth_rows = [
        json.loads(line)
        for line in FIXTURE_TRUTH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(obs_rows) == len(truth_rows) == 90
    for obs in obs_rows:
        validate_batch(obs)
        assert obs["source"] == "simulation"
