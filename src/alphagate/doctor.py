# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""`alphagate doctor` — is this machine ready?"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from .config import Settings


def run_doctor(s: Settings, console: Console) -> bool:
    rows: list[tuple[str, bool, str]] = []

    v = sys.version_info
    rows.append(("Python", v >= (3, 11), f"{v.major}.{v.minor}.{v.micro} (need 3.11 or 3.12)"))

    try:
        import torch
        mps = torch.backends.mps.is_available()
        rows.append(("PyTorch", True, f"{torch.__version__}"))
        rows.append(("Apple GPU (MPS)", mps, "available — forecasts will use it" if mps else "not available — CPU only (slower but fine)"))
    except Exception as e:
        rows.append(("PyTorch", False, f"import failed: {e}"))

    try:
        import timesfm  # noqa: F401
        rows.append(("timesfm package", True, "installed"))
    except Exception as e:
        rows.append(("timesfm package", False, f"import failed: {e}"))

    try:
        import psutil
        gb = psutil.virtual_memory().total / 2**30
        rows.append(("Memory", gb >= 8, f"{gb:.0f} GB (model needs ~2 GB)"))
    except Exception:
        pass

    free = shutil.disk_usage(s.root).free / 2**30
    rows.append(("Disk free", free >= 5, f"{free:.0f} GB (weights ~0.8 GB, full dataset < 1 GB)"))

    from huggingface_hub import hf_hub_download
    for label, mid, size in [("TimesFM 2.5 weights", "google/timesfm-2.5-200m-pytorch", "~800 MB"),
                             ("TimesFM 3.0 weights", "google/timesfm-3.0-pytorch", "~1.3 GB, evaluation-only license")]:
        try:
            p = hf_hub_download(mid, "model.safetensors", local_files_only=True)
            rows.append((label, True, f"cached at {Path(p).parent}"))
        except Exception:
            flag = "" if "2.5" in label else " --model 3.0"
            rows.append((label, True, f"not downloaded yet — `alphagate smoke{flag}` fetches them ({size})"))

    rows.append(("Tiingo API key", bool(s.tiingo_key),
                 "set" if s.tiingo_key else "not set — optional; quick mode uses Yahoo. See .env.example"))

    try:
        import requests
        ok = requests.head("https://huggingface.co", timeout=10).status_code < 500
        rows.append(("Internet", ok, "reachable" if ok else "huggingface.co unreachable"))
    except Exception as e:
        rows.append(("Internet", False, str(e)[:80]))

    latest = s.latest_version()
    rows.append(("Frozen dataset", True, latest or "none yet — run `alphagate freeze --quick`"))

    t = Table(title="alphagate doctor")
    t.add_column("check"); t.add_column("ok", justify="center"); t.add_column("detail")
    all_ok = True
    for name, ok, detail in rows:
        t.add_row(name, "[green]✓[/]" if ok else "[red]✗[/]", detail)
        all_ok &= ok or name in ("Tiingo API key", "Apple GPU (MPS)")
    console.print(t)
    console.print(f"Project folder: {s.root}")
    return all_ok
