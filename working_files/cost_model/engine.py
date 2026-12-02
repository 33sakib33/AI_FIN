"""Cost engine: local box vs API, usage tiers, Pareto frontier.
All money in USD. Volumes are tasks per month."""
import math

HOURS = 730            # hours in a month, machine on 24/7
UTIL_CAP = 0.70        # a box is "full" at 70% busy
AMORT_MONTHS = 36      # straight-line, no interest
FX = 123.75            # BDT per USD, Bangladesh Bank, latest published rate (26 Oct 2026)
KWH_TK = 15.36         # commercial tariff, lower band, BERC 2026
KWH = KWH_TK / FX      # USD per kWh
VOLS = [1_000, 10_000, 100_000, 1_000_000, 10_000_000]
VOL_LABELS = ["1k", "10k", "100k", "1M", "10M"]


def local_monthly(tier, sec_per_task, vol):
    """Monthly USD for `vol` tasks on boxes of `tier` (dict with price, idle_w, load_w).
    Returns (monthly_usd, boxes)."""
    busy_s = vol * sec_per_task
    cap = HOURS * 3600 * UTIL_CAP
    boxes = max(1, math.ceil(busy_s / cap))
    busy_h = busy_s / 3600
    idle_h = boxes * HOURS - busy_h
    kwh = (busy_h * tier["load_w"] + idle_h * tier["idle_w"]) / 1000
    monthly = boxes * tier["price"] / AMORT_MONTHS + kwh * KWH
    return monthly, boxes


def best_local(tiers, candidates, vol):
    """candidates: list of (tier_key, sec_per_task). Pick the cheapest at this volume.
    Returns (usd_per_task, tier_key, boxes, monthly)."""
    best = None
    for key, sec in candidates:
        m, b = local_monthly(tiers[key], sec, vol)
        if best is None or m < best[3]:
            best = (m / vol, key, b, m)
    return best


def api_tokens(p_in, p_out, t_in, t_out, phi_in=1.0, phi_out=1.0,
               cached_in=0, p_cached=None):
    """USD per task for a token-priced API. Prices are USD per 1M tokens.
    cached_in tokens are billed at p_cached (not multiplied by phi)."""
    usd = (phi_in * t_in * p_in + phi_out * t_out * p_out) / 1e6
    if cached_in:
        usd += cached_in * (p_cached if p_cached is not None else p_in) / 1e6
    return usd


def pareto(points):
    """points: list of (id, cost, quality). Lower cost and higher quality are better.
    Returns set of ids on the frontier."""
    front = set()
    for i, ci, qi in points:
        dominated = False
        for j, cj, qj in points:
            if j == i:
                continue
            if cj <= ci and qj >= qi and (cj < ci or qj > qi):
                dominated = True
                break
        if not dominated:
            front.add(i)
    return front


def breakeven(tiers, candidates, api_usd_per_task, lo=1, hi=1e10):
    """Smallest monthly volume at which the local route costs no more than the API."""
    if api_usd_per_task <= 0:
        return None
    f = lambda v: best_local(tiers, candidates, v)[3] - api_usd_per_task * v
    if f(hi) > 0:
        return None
    if f(lo) <= 0:
        return lo
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
        if hi / lo < 1.001:
            break
    return hi


def fmt_usd(x):
    """Format USD per 1,000 tasks compactly."""
    if x is None:
        return "n/a"
    if x >= 1000:
        return f"{x:,.0f}"
    if x >= 100:
        return f"{x:.0f}"
    if x >= 10:
        return f"{x:.1f}"
    if x >= 1:
        return f"{x:.2f}"
    if x >= 0.1:
        return f"{x:.3f}"
    return f"{x:.4f}"


def fmt_vol(v):
    if v is None:
        return "never"
    if v >= 1e9:
        return f"{v/1e9:.1f}B"
    if v >= 1e6:
        return f"{v/1e6:.1f}M"
    if v >= 1e3:
        return f"{v/1e3:.0f}k"
    return f"{v:.0f}"
