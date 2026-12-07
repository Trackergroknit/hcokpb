# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Loading TimesFM on the right device and forecasting in batches.

Two models are supported behind one interface (``model.forecast(horizon, inputs)`` →
``point [N, H]``, ``quantiles [N, H, 10]`` with column 0 = point and 1…9 = q10…q90):

* **TimesFM 2.5** (200M, Apache-2.0) — the default, and the only one allowed anywhere near
  real trading.
* **TimesFM 3.0** (330M) — weights are under a non-commercial license: evaluation and
  research only. Use it to *compare*, never to trade.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

MODEL_ALIASES = {
    "2.5": "google/timesfm-2.5-200m-pytorch",
    "2p5": "google/timesfm-2.5-200m-pytorch",
    "3.0": "google/timesfm-3.0-pytorch",
    "3": "google/timesfm-3.0-pytorch",
}
QUANTILE_INDEX = {"point": 0, "q10": 1, "q20": 2, "q30": 3, "q40": 4, "q50": 5, "q60": 6, "q70": 7, "q80": 8, "q90": 9}


def resolve_model(name: str) -> str:
    """'2.5' / '3.0' shorthands or a full Hugging Face id."""
    return MODEL_ALIASES.get(name.strip().lower(), name.strip())


def is_v3(model_id: str) -> bool:
    return "timesfm-3" in model_id.lower()


def license_note(model_id: str) -> str | None:
    if is_v3(model_id):
        return ("TimesFM 3.0 weights are licensed for non-commercial evaluation and research only. "
                "Results from this model are for comparison; never trade on them.")
    return None


def pick_device(preference: str = "auto") -> str:
    import torch

    if preference in ("auto", ""):
        if torch.backends.mps.is_available():
            return "mps"
        if torch.cuda.is_available():
            return "cuda"
        return "cpu"
    if preference == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("MPS (Apple GPU) requested but not available in this PyTorch build.")
    return preference


# ---- TimesFM 2.5 ----------------------------------------------------------------

def _load_v25(model_id: str, dev: str, max_context: int, horizon: int, batch_size: int):
    import timesfm
    import torch

    torch.set_float32_matmul_precision("high")
    # torch.compile is not supported on MPS; plain eager mode is fast enough for 200M params.
    model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(model_id, torch_compile=False)
    tdev = torch.device(dev)
    model.model.device = tdev          # the inner module decides where inputs go
    model.model.device_count = 1
    model.model.to(tdev).eval()

    # The output patch is 128 steps, so max_horizon is rounded up to a multiple of 128.
    max_h = int(math.ceil(horizon / 128) * 128)
    max_c = int(math.ceil(max_context / 32) * 32)
    model.compile(timesfm.ForecastConfig(
        max_context=max_c,
        max_horizon=max_h,
        normalize_inputs=True,              # per-series scaling; log prices vary a lot in level
        use_continuous_quantile_head=True,  # proper q10…q90 rather than a collapsed band
        force_flip_invariance=True,
        infer_is_positive=False,            # log prices may be < 0 for sub-$1 names; don't clamp
        fix_quantile_crossing=True,
        per_core_batch_size=batch_size,
    ))

    # timesfm builds its padded batch as float64 and moves it to the device *before* casting to
    # float32. CUDA tolerates that; Apple's GPU (MPS) has no float64 and raises. Cast first.
    _decode = model.compiled_decode

    def _decode_f32(horizon_, inputs, masks):
        return _decode(horizon_, np.asarray(inputs, dtype=np.float32), np.asarray(masks, dtype=bool))

    model.compiled_decode = _decode_f32
    model.alphagate_device = dev
    model.alphagate_model_id = model_id
    return model


# ---- TimesFM 3.0 ----------------------------------------------------------------

class TimesFM3Adapter:
    """Gives TimesFM 3.0 the same forecast() shape as 2.5 so the cache and gate need no changes."""

    def __init__(self, model_id: str, dev: str, batch_size: int):
        from timesfm3 import ModelConfig, TimesFM3Evaluator

        self.fc = TimesFM3Evaluator(ModelConfig(checkpoint_path=model_id, per_core_batch_size=batch_size, device=dev))
        self.alphagate_device = dev
        self.alphagate_model_id = model_id
        self.n_quantiles = len(self.fc.config.quantiles)   # 9: 0.1 … 0.9

    def forecast(self, horizon: int, inputs: list[np.ndarray]):
        outs = list(self.fc.predict_batch(
            contexts=[np.asarray(x, dtype=np.float32) for x in inputs],
            horizon=horizon,
            return_quantiles=True,
            use_symmetric_averaging=True,   # the 3.0 analogue of 2.5's flip invariance
            make_positive=False,            # log prices: don't clamp
            sort_quantiles=True,
        ))
        point = np.stack([np.asarray(o.forecast, dtype=np.float32)[:horizon] for o in outs])
        q = np.stack([np.asarray(o.quantiles, dtype=np.float32)[:horizon, :] for o in outs])   # (N, H, 9)
        if q.shape[-1] != 9:
            raise RuntimeError(f"expected 9 quantiles from TimesFM 3.0, got {q.shape[-1]}")
        return point, np.concatenate([point[..., None], q], axis=-1)                          # (N, H, 10)


# ---- public -----------------------------------------------------------------------

def load_model(model_id: str, device: str = "auto", max_context: int = 512, horizon: int = 21,
               batch_size: int = 32):
    """Download (once) and load the requested TimesFM, moved to *device*, ready to forecast."""
    dev = pick_device(device)
    if is_v3(model_id):
        return TimesFM3Adapter(model_id, dev, batch_size)
    return _load_v25(model_id, dev, max_context, horizon, batch_size)


def forecast_many(model, inputs: list[np.ndarray], horizon: int, chunk: int = 512, on_chunk=None):
    """Forecast a list of 1-D arrays. Returns (point [N,H], quantiles [N,H,10])."""
    points, quants = [], []
    for i in range(0, len(inputs), chunk):
        batch = [np.asarray(x, dtype=np.float32) for x in inputs[i:i + chunk]]  # forecast() may mutate its list
        p, q = model.forecast(horizon=horizon, inputs=batch)
        points.append(np.asarray(p)[:, :horizon])
        quants.append(np.asarray(q)[:, :horizon, :])
        if on_chunk:
            on_chunk(min(i + chunk, len(inputs)))
    if not points:
        return np.zeros((0, horizon)), np.zeros((0, horizon, 10))
    return np.concatenate(points), np.concatenate(quants)


def checkpoint_sha(model_id: str, cache_dir: Path) -> str:
    """SHA-256 of the exact weights file used, cached so we only hash the file once."""
    from huggingface_hub import hf_hub_download

    cache_dir.mkdir(parents=True, exist_ok=True)
    memo = cache_dir / "checkpoint_sha.json"
    known = json.loads(memo.read_text()) if memo.exists() else {}
    path = Path(hf_hub_download(model_id, "model.safetensors", local_files_only=True))
    key = f"{model_id}:{path.stat().st_size}"
    if key in known:
        return known[key]
    h = hashlib.sha256()
    with path.open("rb") as f:
        for blk in iter(lambda: f.read(1 << 24), b""):
            h.update(blk)
    known[key] = h.hexdigest()
    memo.write_text(json.dumps(known, indent=2))
    return known[key]
