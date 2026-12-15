"""Best-effort, real system telemetry for the dashboard."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess


def system_summary() -> dict[str, str]:
    result = {"os": platform.platform(), "cpu": platform.processor() or platform.machine(),
              "cores": str(os.cpu_count() or "—"), "cpu_load": "Unavailable", "gpu": "Unavailable"}
    try:
        import psutil
        result["cpu_load"] = f"{psutil.cpu_percent(interval=None):.0f}%"
        freq = psutil.cpu_freq()
        if freq:
            result["cpu_freq"] = f"{freq.current / 1000:.2f} GHz"
    except Exception:
        pass
    if shutil.which("nvidia-smi"):
        try:
            completed = subprocess.run(["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                                        "--format=csv,noheader,nounits"], capture_output=True,
                                       text=True, timeout=1.5, check=False)
            first = completed.stdout.strip().splitlines()[0]
            name, load, used, total = [v.strip() for v in first.split(",")]
            result["gpu"] = name
            result["gpu_load"] = f"{load}%"
            result["gpu_memory"] = f"{used}/{total} MiB"
        except Exception:
            pass
    return result
