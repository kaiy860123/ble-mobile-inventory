"""Select solver anchors without suppressing reception, inventory, or coordinates."""
import numpy as np


def positioning_anchor_ids(config):
    devices = config.get("devices", [])
    explicit = False
    for device in devices:
        if "positioning_enabled" in device:
            explicit = True
            if device.get("role") != "anchor" or type(device["positioning_enabled"]) is not bool:
                raise ValueError("positioning_enabled must be a boolean on an Anchor")
    anchors = [d for d in devices if d.get("role") == "anchor" and d.get("positioning_enabled", True)]
    if explicit:
        if len(anchors) < 3:
            raise ValueError("At least three positioning-enabled Anchors are required")
        xy = np.asarray([d["position"][:2] for d in anchors], dtype=float)
        singular = np.linalg.svd(xy - xy.mean(axis=0), compute_uv=False)
        if singular[-1] < 1e-5 or singular[0] / singular[-1] > 100:
            raise ValueError("Positioning-enabled Anchors are collinear or ill-conditioned")
    return frozenset(d["id"] for d in anchors)
