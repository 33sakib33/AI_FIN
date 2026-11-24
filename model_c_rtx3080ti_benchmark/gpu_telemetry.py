"""GPU telemetry (Section 7.3).

Primary energy measure: delta of NVML nvmlDeviceGetTotalEnergyConsumption (mJ) across each request window.
Sampled power is NEVER integrated for energy. A 100 ms sampler records power mean/peak, utilisation,
temperature, SM clock and VRAM. Falls back to nvidia-smi sampling only if NVML is unavailable (energy -> NA).
"""
from __future__ import annotations

import statistics
import subprocess
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field


@dataclass
class Window:
    source: str
    energy_j: float | None = None
    power_mean_w: float | None = None
    power_peak_w: float | None = None
    util_mean: float | None = None
    temp_max: float | None = None
    sm_clock_mean: float | None = None
    vram_peak_mb: float | None = None
    seconds: float | None = None
    n_samples: int = 0
    t_start_unix: float | None = None
    t_end_unix: float | None = None
    samples: list = field(default_factory=list, repr=False)


class GpuTelemetry:
    def __init__(self, index: int = 0, interval_ms: int = 100):
        self.interval = interval_ms / 1000.0
        self.index = index
        self.nv = None
        self.source = "nvidia-smi"
        self.energy_supported = False
        try:
            import pynvml

            pynvml.nvmlInit()
            self.nv = pynvml
            self.h = pynvml.nvmlDeviceGetHandleByIndex(index)
            self.source = "nvml"
            try:
                pynvml.nvmlDeviceGetTotalEnergyConsumption(self.h)
                self.energy_supported = True
            except pynvml.NVMLError:
                self.energy_supported = False
        except Exception:  # noqa: BLE001
            self.nv = None

    # ------------------------------------------------------------------ static info
    def static_info(self) -> dict:
        info = {"telemetry_source": self.source, "nvml_energy_counter": self.energy_supported}
        if self.nv:
            nv = self.nv
            def safe(fn, *a):
                try:
                    v = fn(*a)
                    return v.decode() if isinstance(v, bytes) else v
                except Exception:  # noqa: BLE001
                    return "NA"
            mw = lambda v: v / 1000 if isinstance(v, (int, float)) else "NA"  # noqa: E731
            info.update({
                "gpu_name": safe(nv.nvmlDeviceGetName, self.h),
                "driver_version": safe(nv.nvmlSystemGetDriverVersion),
                "cuda_driver_version": safe(nv.nvmlSystemGetCudaDriverVersion),
                "vbios_version": safe(nv.nvmlDeviceGetVbiosVersion, self.h),
                "power_limit_w": mw(safe(nv.nvmlDeviceGetPowerManagementLimit, self.h)),
                "enforced_power_limit_w": mw(safe(nv.nvmlDeviceGetEnforcedPowerLimit, self.h)),
                "vram_total_mb": safe(lambda: nv.nvmlDeviceGetMemoryInfo(self.h).total / 2**20),
            })
            cv = info["cuda_driver_version"]
            if isinstance(cv, int):
                info["cuda_driver_version"] = f"{cv // 1000}.{(cv % 1000) // 10}"
        else:
            q = self._smi("name,driver_version,power.limit,vbios_version,memory.total")
            if q:
                info.update(dict(zip(["gpu_name", "driver_version", "power_limit_w", "vbios_version", "vram_total_mb"], q)))
        return info

    # ------------------------------------------------------------------ primitives
    def energy_mj(self) -> int | None:
        if self.nv and self.energy_supported:
            return self.nv.nvmlDeviceGetTotalEnergyConsumption(self.h)
        return None

    def _smi(self, fields: str) -> list[str] | None:
        try:
            r = subprocess.run(["nvidia-smi", f"--id={self.index}", f"--query-gpu={fields}",
                                "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5)
            return [x.strip() for x in r.stdout.strip().split(",")]
        except Exception:  # noqa: BLE001
            return None

    def sample(self) -> dict:
        if self.nv:
            nv, h = self.nv, self.h
            try:
                u = nv.nvmlDeviceGetUtilizationRates(h)
                return {
                    "t": time.time(),
                    "power_w": nv.nvmlDeviceGetPowerUsage(h) / 1000.0,
                    "util": u.gpu,
                    "temp": nv.nvmlDeviceGetTemperature(h, nv.NVML_TEMPERATURE_GPU),
                    "sm_clock": nv.nvmlDeviceGetClockInfo(h, nv.NVML_CLOCK_SM),
                    "vram_mb": nv.nvmlDeviceGetMemoryInfo(h).used / 2**20,
                }
            except Exception:  # noqa: BLE001
                return {}
        q = self._smi("power.draw,utilization.gpu,temperature.gpu,clocks.sm,memory.used")
        if not q:
            return {}
        try:
            p, u, t, c, m = (float(x) for x in q)
        except ValueError:
            return {}
        return {"t": time.time(), "power_w": p, "util": u, "temp": t, "sm_clock": c, "vram_mb": m}

    # ------------------------------------------------------------------ windows
    @contextmanager
    def measure(self):
        """Wrap one request (or one concurrent batch). Yields a Window filled on exit."""
        w = Window(source=self.source)
        stop = threading.Event()
        samples: list[dict] = []

        def loop():
            while not stop.is_set():
                s = self.sample()
                if s:
                    samples.append(s)
                stop.wait(self.interval)

        th = threading.Thread(target=loop, daemon=True)
        e0 = self.energy_mj()
        w.t_start_unix = time.time()
        t0 = time.perf_counter()
        th.start()
        try:
            yield w
        finally:
            stop.set()
            th.join(timeout=2)
            e1 = self.energy_mj()
            w.seconds = time.perf_counter() - t0
            w.t_end_unix = time.time()
            if e0 is not None and e1 is not None:
                w.energy_j = (e1 - e0) / 1000.0
            _fill(w, samples)

    def idle_baseline(self, seconds: float) -> Window:
        with self.measure() as w:
            time.sleep(seconds)
        return w


def _fill(w: Window, samples: list[dict]) -> None:
    w.n_samples = len(samples)
    w.samples = samples
    if not samples:
        return
    p = [s["power_w"] for s in samples]
    w.power_mean_w = statistics.fmean(p)
    w.power_peak_w = max(p)
    w.util_mean = statistics.fmean(s["util"] for s in samples)
    w.temp_max = max(s["temp"] for s in samples)
    w.sm_clock_mean = statistics.fmean(s["sm_clock"] for s in samples)
    w.vram_peak_mb = max(s["vram_mb"] for s in samples)


if __name__ == "__main__":
    t = GpuTelemetry()
    info = t.static_info()
    print({k: info[k] for k in info})
    w = t.idle_baseline(2)
    print(f"source={w.source} energy_j={w.energy_j} mean_w={w.power_mean_w} samples={w.n_samples}")
