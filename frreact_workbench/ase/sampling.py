"""Spatial sampling helpers for 3D multiscale feature stacks."""
from __future__ import annotations

import hashlib
from typing import Dict, Sequence

import numpy as np


def sample_features(feature_stack: np.ndarray, coords_zyx: np.ndarray,
                    origin_zyx: Sequence[int] = (0, 0, 0)) -> np.ndarray:
    """Sample feature vectors at global coordinates.

    ``feature_stack`` covers a block.  ``origin_zyx`` maps block-local indices to
    global coordinates; coordinates outside the block are rejected rather than
    silently wrapped.
    """
    stack = np.asarray(feature_stack)
    if stack.ndim != 4:
        raise ValueError("feature_stack must be (F, Z, Y, X)")
    coords = np.asarray(coords_zyx, dtype=np.int64)
    if coords.ndim != 2 or coords.shape[1] != 3:
        raise ValueError("coords_zyx must be (N, 3)")
    origin = tuple(int(v) for v in origin_zyx)
    local = coords - np.asarray(origin, dtype=np.int64)
    if local.size and (local < 0).any():
        raise ValueError("There are coordinates below the block starting point")
    nz, ny, nx = stack.shape[1:]
    if local.size and ((local[:, 0] >= nz) | (local[:, 1] >= ny) | (local[:, 2] >= nx)).any():
        raise ValueError("There are coordinates beyond the feature block range")
    return stack[:, local[:, 0], local[:, 1], local[:, 2]].T


def spatial_split(coords_zyx: np.ndarray, labels: np.ndarray,
                  block_zyx: Sequence[int] = (32, 32, 32),
                  train_fraction: float = 0.7, val_fraction: float = 0.15,
                  seed: int = 0) -> Dict[str, np.ndarray]:
    """Split by spatial blocks, not random voxels, to limit leakage.

    Returns boolean masks for ``train``, ``val`` and ``test``.  Every block is
    assigned as a whole; blocks are ordered by a stable hash so the split is
    reproducible across runs and machines.
    """
    coords = np.asarray(coords_zyx, dtype=np.int64)
    labels = np.asarray(labels, dtype=object)
    if coords.shape[0] != labels.shape[0]:
        raise ValueError("Coordinates do not match the number of labels")
    if coords.shape[0] == 0:
        empty = np.zeros(0, dtype=bool)
        return {"train": empty, "val": empty, "test": empty}
    block = tuple(max(1, int(v)) for v in block_zyx)
    if len(block) != 3:
        raise ValueError("block_zyx must have 3 items")
    block_ids = {tuple((coords[i] // np.asarray(block, dtype=np.int64)).tolist())
                 for i in range(coords.shape[0])}
    ordered = sorted(block_ids, key=lambda b: hashlib.sha256(
        ("%s|%s" % (seed, b)).encode("utf-8")).hexdigest())
    n = len(ordered)
    n_train = max(1, int(round(n * train_fraction))) if n >= 3 else n
    n_val = max(0, int(round(n * val_fraction))) if n >= 3 else 0
    if n_train + n_val >= n:
        n_train = max(1, n - 1)
        n_val = max(0, n - n_train - 1)
    train_blocks = set(ordered[:n_train])
    val_blocks = set(ordered[n_train:n_train + n_val])
    test_blocks = set(ordered[n_train + n_val:])
    masks = {"train": [], "val": [], "test": []}
    for i in range(coords.shape[0]):
        key = tuple((coords[i] // np.asarray(block, dtype=np.int64)).tolist())
        if key in train_blocks:
            masks["train"].append(True)
        else:
            masks["train"].append(False)
        masks["val"].append(key in val_blocks)
        masks["test"].append(key in test_blocks)
    out = {k: np.asarray(v, dtype=bool) for k, v in masks.items()}
    if not out["train"].any():
        # Degenerate tiny sets still need a train sample; record the compromise.
        out["train"][0] = True
        out["val"][0] = False
        out["test"][0] = False
    return out
