"""RQ3 figures rendered with Pillow (matplotlib is not in the project venv).

  python make_rq3_figures.py

Reads only result CSVs written by cost_model_4opt.py --mc and feasibility_maps.py:
  results/feasibility_cost_curves.csv, results/feasibility_breakeven.csv, results/feasibility_map_grid.csv,
  results/sobol_indices.csv
Writes 2000 px wide PNGs (2x of a 1000-unit layout) to results/figures/:
  fig_rq3_cost_vs_volume.png, fig_rq3_map_t6b_en.png, fig_rq3_sobol.png, fig_rq3_residency_premium.png
Main case only (C model rule best_pass, A1 pass band_low = equal quality, base inputs).
"""
from __future__ import annotations

import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
RES = ROOT / "results"
OUT = RES / "figures"
S = 2                                   # render scale: layout units -> pixels
FONT_R, FONT_B = r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"
SURFACE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
COL = {"A1_cheapest": "#2a78d6", "C_base": "#eb6834", "C_low": "#1baf7a", "A1_bls": "#eda100"}
LABEL = {"A1_cheapest": "A1-cheapest", "C_base": "C base box", "C_low": "C low-cost box", "A1_bls": "A1-big-lab-small"}
KEY_COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
FIG_KEYS = [("t1", "all", "bn"), ("t9", "all", "bl"), ("t4b", "all", "bn"), ("t6b", "all", "en")]
KEY_DESC = {"t1": "reading comprehension", "t9": "bank intent", "t4b": "printed OCR", "t6b": "fabric fault QC"}
RULE, THINK, BAND = "best_pass", "think_false_only", "band_low"     # main variant (C rule, think basis), A1 band
PARAM = {"api_price_multiplier": "API price multiplier", "api_friction_gamma": "Payment friction γ",
         "fx_bdt_per_usd": "FX rate (BDT/USD)", "life_years": "C box life (years)", "capex_multiplier": "Capex multiplier",
         "maintenance_share_per_year": "Maintenance share per year", "staff_multiplier": "Staff cost multiplier",
         "salvage_share": "Salvage share", "c_seconds_multiplier": "C seconds-per-task multiplier",
         "utilization_cap": "Utilisation cap", "c_energy_multiplier": "C energy-per-task multiplier",
         "alpha_backup_share": "Diesel backup share α", "k_wall": "Wall-power factor k_wall", "pue_edge": "PUE (office)",
         "grid_tariff_multiplier": "Grid tariff multiplier", "diesel_bdt_per_litre": "Diesel price (BDT/L)",
         "generator_sfc_l_per_kwh": "Generator fuel use (L/kWh)", "generator_om_bdt_per_kwh": "Generator O&M (BDT/kWh)",
         "gpu_rental_price_multiplier": "GPU rental price multiplier"}


# --------------------------------------------------------------------------- drawing helpers
def fmt_q(v: float) -> str:
    """1e3 -> 1k, 1e6 -> 1M, 2.46e6 -> 2.5M."""
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "k")):
        if v >= div:
            x = v / div
            return f"{x:.0f}{suf}" if abs(x - round(x)) < 1e-9 or x >= 10 else f"{x:.2g}{suf}"
    return f"{v:.3g}"


def fmt_bdt(v: float) -> str:
    return fmt_q(v) if v >= 1000 else (f"{v:g}" if v >= 1 else f"{v:.10f}".rstrip("0"))


class Fig:
    def __init__(self, w: float, h: float):
        self.w, self.h = w, h
        self.img = Image.new("RGB", (int(w * S), int(h * S)), SURFACE)
        self.d = ImageDraw.Draw(self.img)
        self._f = {}
        self.boxes = []                      # text boxes in layout units, for the collision check

    def font(self, size, bold=False):
        k = (size, bold)
        if k not in self._f:
            self._f[k] = ImageFont.truetype(FONT_B if bold else FONT_R, int(round(size * S)))
        return self._f[k]

    def tsize(self, s, size, bold=False):
        l, t, r, b = self.font(size, bold).getbbox(s)
        return (r - l) / S, (b - t) / S

    def text(self, x, y, s, size, color=INK, bold=False, anchor="ls", track=True, halo=False):
        f = self.font(size, bold)
        if halo:   # surface-coloured box so a label stays readable where it crosses a line
            l, t, r, b = self.d.textbbox((x * S, y * S), s, font=f, anchor=anchor)
            self.d.rectangle([l - 3 * S, t - 2 * S, r + 3 * S, b + 2 * S], fill=SURFACE)
        self.d.text((x * S, y * S), s, font=f, fill=color, anchor=anchor)
        if track:
            l, t, r, b = self.d.textbbox((x * S, y * S), s, font=f, anchor=anchor)
            self.boxes.append((l / S, t / S, r / S, b / S, s))

    def vtext(self, cx, cy, s, size, color=INK2, bold=False):
        f = self.font(size, bold)
        l, t, r, b = f.getbbox(s)
        im = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((2 - l, 2 - t), s, font=f, fill=color)
        im = im.rotate(90, expand=True)
        x0, y0 = int(cx * S - im.width / 2), int(cy * S - im.height / 2)
        self.img.paste(im, (x0, y0), im)
        self.boxes.append((x0 / S, y0 / S, (x0 + im.width) / S, (y0 + im.height) / S, s))

    def line(self, pts, color, width=2.0):
        self.d.line([(x * S, y * S) for x, y in pts], fill=color, width=max(1, int(round(width * S))), joint="curve")

    def hair(self, pts, color=GRID):
        self.d.line([(x * S, y * S) for x, y in pts], fill=color, width=1)

    def dashed(self, x0, x1, y, color, width=1.5, dash=6, gap=4):
        x = x0
        while x < x1:
            self.line([(x, y), (min(x + dash, x1), y)], color, width)
            x += dash + gap

    def rect(self, x0, y0, x1, y1, fill, radius=0):
        box = [x0 * S, y0 * S, x1 * S, y1 * S]
        if radius:
            self.d.rounded_rectangle(box, radius=radius * S, fill=fill)
        else:
            self.d.rectangle(box, fill=fill)

    def marker(self, x, y, color, d=9.0, ring=2.0):
        r, rr = d / 2, d / 2 + ring
        self.d.ellipse([(x - rr) * S, (y - rr) * S, (x + rr) * S, (y + rr) * S], fill=SURFACE)
        self.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=color)

    def title(self, title, subtitle):
        size, ssize = 16.5, 10.5
        while self.tsize(title, size, True)[0] > self.w - 64 and size > 12:      # never run past the canvas
            size -= 0.5
        while self.tsize(subtitle, ssize)[0] > self.w - 64 and ssize > 8.5:
            ssize -= 0.25
        self.text(32, 34, title, size, INK, bold=True)
        self.text(32, 55, subtitle, ssize, INK2)

    def legend(self, items, y, x=32, line=False):
        for lab, col in items:
            if line:
                self.line([(x, y), (x + 18, y)], col, 2.5)
            else:
                self.rect(x, y - 5, x + 12, y + 5, col, radius=2)
            self.text(x + (24 if line else 17), y + 4, lab, 10, INK2)
            x += (24 if line else 17) + self.tsize(lab, 10)[0] + 20

    def collisions(self):
        """Pairs of overlapping text boxes and boxes outside the canvas."""
        bad = []
        bx = self.boxes
        for i in range(len(bx)):
            a = bx[i]
            if a[0] < -0.5 or a[1] < -0.5 or a[2] > self.w + 0.5 or a[3] > self.h + 0.5:
                bad.append(("clipped", a[4]))
            for j in range(i + 1, len(bx)):
                b = bx[j]
                if a[0] < b[2] - 0.5 and b[0] < a[2] - 0.5 and a[1] < b[3] - 0.5 and b[1] < a[3] - 0.5:
                    bad.append((a[4], b[4]))
        return bad

    def save(self, name):
        OUT.mkdir(parents=True, exist_ok=True)
        p = OUT / name
        self.img.save(p, dpi=(200, 200))
        return p


class Panel:
    """Plot area with log (or linear) axes; maps data to layout units."""

    def __init__(self, fig, x0, y0, x1, y1, xlim, ylim, xlog=True, ylog=True):
        self.f, self.x0, self.y0, self.x1, self.y1 = fig, x0, y0, x1, y1
        self.xlim, self.ylim, self.xlog, self.ylog = xlim, ylim, xlog, ylog

    def _t(self, v, lim, log):
        a, b = (math.log10(lim[0]), math.log10(lim[1])) if log else lim
        v = math.log10(v) if log else v
        return (v - a) / (b - a)

    def X(self, v):
        return self.x0 + self._t(v, self.xlim, self.xlog) * (self.x1 - self.x0)

    def Y(self, v):
        return self.y1 - self._t(v, self.ylim, self.ylog) * (self.y1 - self.y0)

    def axes(self, xticks, yticks, xfmt, yfmt, xtitle, ytitle, ytitle_dx=50):
        f = self.f
        for v in yticks:
            y = self.Y(v)
            f.hair([(self.x0, y), (self.x1, y)])
            f.text(self.x0 - 6, y, yfmt(v), 9, MUTED, anchor="rm")
        for v in xticks:
            x = self.X(v)
            f.hair([(x, self.y0), (x, self.y1)])
            f.text(x, self.y1 + 6, xfmt(v), 9, MUTED, anchor="mt")
        f.line([(self.x0, self.y1), (self.x1, self.y1)], AXIS, 1)
        f.line([(self.x0, self.y0), (self.x0, self.y1)], AXIS, 1)
        f.text((self.x0 + self.x1) / 2, self.y1 + 24, xtitle, 9.5, INK2, anchor="mt")
        if ytitle:
            f.vtext(self.x0 - ytitle_dx, (self.y0 + self.y1) / 2, ytitle, 9.5, INK2)


def decades(lo, hi):
    a, b = math.floor(math.log10(lo) + 1e-9), math.ceil(math.log10(hi) - 1e-9)
    return [10.0 ** e for e in range(a, b + 1)]


def place_labels(items, ymin, ymax, gap):
    """items [(y_desired, payload)] -> [(y, payload)] with at least `gap` between labels, inside [ymin, ymax]."""
    items = sorted(items, key=lambda t: t[0])
    ys = [min(max(y, ymin), ymax) for y, _ in items]
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gap)
    if ys and ys[-1] > ymax:
        ys[-1] = ymax
        for i in range(len(ys) - 2, -1, -1):
            ys[i] = min(ys[i], ys[i + 1] - gap)
    return [(y, p) for y, (_, p) in zip(ys, items)]


def kname(k):
    return f"{k[0]} {k[2]}"


def read(name):
    p = RES / name
    if not p.exists():
        raise SystemExit(f"{p} missing: run cost_model_4opt.py --mc N and feasibility_maps.py first")
    return pd.read_csv(p, keep_default_na=False, low_memory=False)


def num(s):
    return pd.to_numeric(s, errors="coerce")


# --------------------------------------------------------------------------- figure 1: cost vs volume
def fig_cost_vs_volume(curves, be):
    f = Fig(1000, 820)
    qstar = {}
    for k in FIG_KEYS:
        for c in ("C_base", "C_low"):
            for ref in ("A1_cheapest", "A1_bls"):
                r = be[(be.c_model_rule == RULE) & (be.task == k[0]) & (be.subgroup == k[1]) & (be.language == k[2])
                       & (be.measure == "q_star_base_tasks_per_month") & (be.comparator == c) & (be.a1_ref == ref)
                       & (be.pass_band == BAND)]
                qstar[(k, c, ref)] = float(r["value"].iloc[0]) if len(r) and r["value"].iloc[0] not in ("NA", "") else None
    cross = [k for k in FIG_KEYS if qstar[(k, "C_base", "A1_cheapest")] or qstar[(k, "C_low", "A1_cheapest")]]
    none_ = [kname(k) for k in FIG_KEYS if k not in cross]
    if cross:
        qs = [q for k in cross for q in (qstar[(k, "C_base", "A1_cheapest")], qstar[(k, "C_low", "A1_cheapest")]) if q]
        title = (f"A1-cheapest stays cheapest up to 100M tasks/month for {', '.join(none_)}; "
                 f"{', '.join(kname(k) for k in cross)} crosses over at {fmt_q(min(qs))} tasks/month")
    else:
        title = "A1-cheapest is the cheapest option at every volume up to 100M tasks/month in all four tasks"
    f.title(title, "Cost per successful task, BDT, both axes log scale. Equal quality: each C box runs the best-pass model, "
                   "A1 pass = best local pass rate (thinking-off runs). Base inputs, 2 Nov 2026.")
    f.legend([(LABEL[o], COL[o]) for o in ("C_base", "C_low", "A1_cheapest", "A1_bls")], 82, line=True)
    cw, ch, top = 484, 352, 104
    for i, k in enumerate(FIG_KEYS):
        cx, cy = 16 + (i % 2) * (cw + 0), top + (i // 2) * ch
        d = curves[(curves.c_model_rule == RULE) & (curves.task == k[0]) & (curves.subgroup == k[1])
                   & (curves.language == k[2])].copy()
        if d.empty:
            continue
        q = num(d["volume_q_per_month"]).to_numpy()
        ser = {o: num(d[f"cps_{o}"]).to_numpy() for o in ("C_base", "C_low", "A1_cheapest", "A1_bls")}
        allv = np.concatenate([v[np.isfinite(v)] for v in ser.values()])
        ylim = (decades(allv.min(), allv.max())[0], decades(allv.min(), allv.max())[-1])
        p = Panel(f, cx + 66, cy + 30, cx + cw - 104, cy + ch - 56, (1e3, 1e8), ylim)
        f.text(p.x0, cy + 18, f"{kname(k)}: {KEY_DESC.get(k[0], '')}", 11, INK, bold=True)
        p.axes(decades(1e3, 1e8), decades(*ylim), fmt_q, fmt_bdt, "Monthly tasks (log scale)",
               "Cost per successful task (BDT)" if i % 2 == 0 else "", ytitle_dx=52)
        ends = []
        for o in ("A1_bls", "A1_cheapest", "C_low", "C_base"):
            v = ser[o]
            ok = np.isfinite(v)
            pts = [(p.X(a), p.Y(b)) for a, b in zip(q[ok], v[ok])]
            if o.startswith("A1"):
                pts = [(p.X(1e3), p.Y(v[ok][0])), (p.X(1e8), p.Y(v[ok][0]))]
            f.line(pts, COL[o], 2.0)
            ends.append((pts[-1][1], o))
        # crossovers: markers on the A1 line at Q*, in the C option's colour
        ann = []
        for c in ("C_base", "C_low"):
            for ref in ("A1_cheapest", "A1_bls"):
                qq = qstar[(k, c, ref)]
                if qq and 1e3 <= qq <= 1e8:
                    y = p.Y(ser[ref][np.isfinite(ser[ref])][0])
                    ann.append((p.X(qq), y, c, ref, qq))
        for x, y, c, ref, qq in ann:
            f.marker(x, y, COL[c])
        placed = [(a[0] - 8, a[1] - 8, a[0] + 8, a[1] + 8) for a in ann]     # keep labels off the markers
        for x, y, c, ref, qq in sorted(ann, key=lambda a: a[0]):
            s = f"Q* {fmt_q(qq)}"
            w, h = f.tsize(s, 8.5)
            for dx, dy in ((0, -11), (0, 21), (-w / 2 - 12, -11), (w / 2 + 12, 21), (0, -25), (0, 35)):
                box = (x + dx - w / 2 - 3, y + dy - h - 2, x + dx + w / 2 + 3, y + dy + 2)
                if all(box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3] for b in placed):
                    break
            placed.append(box)
            f.text(x + dx, y + dy, s, 8.5, INK2, anchor="ms", halo=True)
        # direct labels at line ends (stub in series colour, text in ink)
        for y, o in place_labels(ends, p.y0 + 4, p.y1 - 4, 13):
            f.line([(p.x1 + 6, y), (p.x1 + 16, y)], COL[o], 2.0)
            f.text(p.x1 + 20, y, LABEL[o], 8.5, INK2, anchor="lm")
    f.text(32, 812, "Markers: crossover volume Q* (first volume at which that C box is no dearer than the A1 line it sits on), "
                    "labelled in tasks/month. C cost steps up each time another box is needed.", 9, MUTED)
    return f, f.save("fig_rq3_cost_vs_volume.png")


# --------------------------------------------------------------------------- figure 2: feasibility map t6b en
def fig_map(grid, key=("t6b", "all", "en")):
    f = Fig(1000, 800)
    d = grid[(grid.c_model_rule == RULE) & (grid.task == key[0]) & (grid.subgroup == key[1]) & (grid.language == key[2])]
    panels = (("fx", "FX rate (BDT per USD)"), ("gamma", "Payment friction γ (multiplier)"),
              ("energy", "Blended electricity price (BDT/kWh)"), ("capex", "Capex multiplier (x landed capex)"))
    win_col = {"A1_cheapest": COL["A1_cheapest"], "C_base": COL["C_base"], "C_low": COL["C_low"]}
    report, qfirst, counts = [], [], Counter()
    for dn, _ in panels:
        dd = d[d.driver == dn]
        counts.update(dd["cheapest_option"].tolist())
        for _, g in dd.groupby("driver_value"):
            g = g.assign(q=num(g["volume_q_per_month"])).sort_values("q")
            cw = g[g.cheapest_option.isin(["C_base", "C_low"])]
            if len(cw):
                qfirst.append(float(cw["q"].iloc[0]))
    report.append(f"A1-big-lab-small wins {counts.get('A1_bls', 0)} cells of the t6b en map"
                  + (" (drawn in muted grey, not given a colour)" if counts.get("A1_bls") else ""))
    # smallest volume from which every cell of every panel is won by a C box
    dq = d[d.driver.isin([p_[0] for p_ in panels])].assign(q=lambda x: num(x["volume_q_per_month"]))
    allc = dq.groupby("q")["cheapest_option"].agg(lambda s: bool(s.isin(["C_base", "C_low"]).all())).sort_index()
    q_all = None
    for qv in allc.index[::-1]:
        if not allc[qv]:
            break
        q_all = qv
    if qfirst and q_all:
        title = (f"{kname(key)}: A1-cheapest wins every case below {fmt_q(min(qfirst))} tasks/month; from "
                 f"{fmt_q(q_all)} up a C box always wins")
    elif qfirst:
        title = f"{kname(key)}: A1-cheapest wins every case below {fmt_q(min(qfirst))} tasks/month"
    else:
        title = f"{kname(key)}: A1-cheapest wins every cell"
    f.title(title, "Cheapest option per cell at equal quality (C = best-pass model, A1 pass = best local pass rate, "
                   "thinking-off runs); one driver varied at a time, other inputs at base, 2 Nov 2026.")
    f.legend([(LABEL[o], win_col[o]) for o in ("A1_cheapest", "C_base", "C_low")], 82)
    cw, ch, top = 484, 346, 102
    for i, (dn, ytitle) in enumerate(panels):
        cx, cy = 16 + (i % 2) * cw, top + (i // 2) * ch
        dd = d[d.driver == dn].assign(q=num(d[d.driver == dn]["volume_q_per_month"]),
                                      dv=num(d[d.driver == dn]["driver_value"]))
        qs = np.sort(dd["q"].unique())
        dvs = np.sort(dd["dv"].unique())
        lq = np.log10(qs)
        dl = lq[1] - lq[0]
        xe = 10 ** np.concatenate([[lq[0] - dl / 2], (lq[:-1] + lq[1:]) / 2, [lq[-1] + dl / 2]])
        p = Panel(f, cx + 74, cy + 30, cx + cw - 20, cy + ch - 56, (xe[0], xe[-1]), (0, len(dvs)), ylog=False)
        f.text(p.x0, cy + 18, {"fx": "Volume x FX", "gamma": "Volume x payment friction",
                               "energy": "Volume x electricity price (tariff x diesel share x diesel price)",
                               "capex": "Volume x capex (import duty and hardware price)"}[dn], 11, INK, bold=True)
        rowh = (p.y1 - p.y0) / len(dvs)
        gap = min(2.0, rowh / 4)
        cell = {}
        for _, r in dd.iterrows():
            cell[(r["dv"], r["q"])] = r["cheapest_option"]
        for yi, dv in enumerate(dvs):
            # energy has duplicate prices (alpha = 0 makes diesel irrelevant): rows stay separate, sorted by price
            for xi, qq in enumerate(qs):
                w = cell.get((dv, qq), "NA")
                colr = win_col.get(w, GRID if w == "NA" else MUTED)
                f.rect(p.X(xe[xi]) + gap / 2, p.y1 - (yi + 1) * rowh + gap / 2, p.X(xe[xi + 1]) - gap / 2,
                       p.y1 - yi * rowh - gap / 2, colr)
        for v in decades(1e3, 1e8):
            x = p.X(v)
            f.text(x, p.y1 + 6, fmt_q(v), 9, MUTED, anchor="mt")
            f.hair([(x, p.y1), (x, p.y1 + 3)], AXIS)
        f.line([(p.x0, p.y1), (p.x1, p.y1)], AXIS, 1)
        step = max(1, int(math.ceil(len(dvs) / 9)))
        for yi in range(0, len(dvs), step):
            dv = dvs[yi]
            lab = (f"{dv:.5g}" if dn != "energy" else f"{dv:.1f}")
            f.text(p.x0 - 6, p.y1 - (yi + 0.5) * rowh, lab, 9, MUTED, anchor="rm")
        f.text((p.x0 + p.x1) / 2, p.y1 + 24, "Monthly tasks (log scale)", 9.5, INK2, anchor="mt")
        f.vtext(p.x0 - 56, (p.y0 + p.y1) / 2, ytitle, 9.5, INK2)
    return f, f.save("fig_rq3_map_t6b_en.png"), report


# --------------------------------------------------------------------------- figure 3: Sobol
def fig_sobol(sob):
    f = Fig(1000, 700)
    s = sob[(sob.c_model_rule == RULE) & (sob.parameter != "all")].copy()
    for c in ("ST", "ST_lo", "ST_hi"):
        s[c] = num(s[c])
    nkeys = s.groupby(["task", "subgroup", "language"]).ngroups
    targets = (("A1_cheapest_cps", "A1-cheapest cost per success"),
               ("C_base_cps_Q", "C base box cost per success at 100k tasks/month"),
               ("C_base_cps_full", "C base box cost per success at full load"),
               ("log_C_base_over_A1_bls_full", "log(C base box / A1-big-lab-small), full load"))
    tops = {}
    for t, _ in targets:
        g = s[s.target == t].groupby("parameter").agg(st=("ST", "median"), lo=("ST_lo", "median"), hi=("ST_hi", "median"))
        g = g[g.st >= 0.005].sort_values("st", ascending=False).head(5)
        tops[t] = g
    t1 = {t: (tops[t].index[0] if len(tops[t]) else "") for t, _ in targets}

    short = {"api_price_multiplier": "API price", "api_friction_gamma": "payment friction", "fx_bdt_per_usd": "FX",
             "life_years": "box life", "capex_multiplier": "capex", "maintenance_share_per_year": "maintenance",
             "staff_multiplier": "staff cost", "salvage_share": "salvage", "c_seconds_multiplier": "C speed",
             "utilization_cap": "utilisation", "c_energy_multiplier": "C energy"}

    def nm(t, i):
        return short.get(tops[t].index[i], PARAM.get(tops[t].index[i], tops[t].index[i])) if len(tops[t]) > i else "NA"
    title = (f"{nm('A1_cheapest_cps', 0)} drives A1 cost; {nm('C_base_cps_Q', 0)} and {nm('C_base_cps_Q', 1)} drive C at "
             f"100k tasks/month, {nm('C_base_cps_full', 0)} and {nm('C_base_cps_full', 1)} at full load")
    title = title[0].upper() + title[1:]
    n_draw = int(np.nanmedian(num(s["n_valid"]))) if "n_valid" in s else None
    f.title(title, f"Total-order Sobol index ST, median over {nkeys} tasks (equal quality, C = best-pass model, thinking off); "
                   "whiskers: "
                   f"median per-task 95% bootstrap interval. Saltelli design, N = {n_draw if n_draw else 'NA'}.")
    cw, ch, top = 484, 290, 92
    for i, (t, ttl) in enumerate(targets):
        cx, cy = 16 + (i % 2) * cw, top + (i // 2) * ch
        g = tops[t]
        p = Panel(f, cx + 196, cy + 34, cx + cw - 46, cy + ch - 52, (0, 1.0), (0, 5), xlog=False, ylog=False)
        f.text(cx + 16, cy + 20, ttl, 11, INK, bold=True)
        for v in (0, 0.25, 0.5, 0.75, 1.0):
            x = p.X(v)
            f.hair([(x, p.y0), (x, p.y1)])
            f.text(x, p.y1 + 6, f"{v:g}", 9, MUTED, anchor="mt")
        f.line([(p.x0, p.y0), (p.x0, p.y1)], AXIS, 1)
        f.line([(p.x0, p.y1), (p.x1, p.y1)], AXIS, 1)
        f.text((p.x0 + p.x1) / 2, p.y1 + 24, "Total-order index ST (share of output variance)", 9.5, INK2, anchor="mt")
        rowh = (p.y1 - p.y0) / 5
        for j, (par, r) in enumerate(g.iterrows()):
            yc = p.y0 + (j + 0.5) * rowh
            bh = min(16.0, rowh * 0.55)
            f.rect(p.x0, yc - bh / 2, max(p.X(min(r.st, 1.0)), p.x0 + 1.5), yc + bh / 2, COL["A1_cheapest"], radius=2)
            lo, hi = max(0.0, r.lo), min(1.0, r.hi)
            if np.isfinite(lo) and np.isfinite(hi):
                f.line([(p.X(lo), yc), (p.X(hi), yc)], INK2, 1.25)
                for xx in (p.X(lo), p.X(hi)):
                    f.line([(xx, yc - 4), (xx, yc + 4)], INK2, 1.25)
            f.text(p.x0 - 8, yc, PARAM.get(par, par), 9.5, INK, anchor="rm")
            xe = max(p.X(min(r.st, 1.0)), p.X(hi) if np.isfinite(hi) else 0)
            f.text(min(xe + 6, p.x1 + 40), yc, f"{r.st:.2f}", 9, INK2, anchor="lm")
        if len(g) < 5:
            f.text(p.x0 + 8, p.y0 + (len(g) + 0.5) * rowh, "all other parameters: median ST < 0.005", 9, MUTED, anchor="lm")
    return f, f.save("fig_rq3_sobol.png"), t1


# --------------------------------------------------------------------------- figure 4: residency premium
def fig_residency(curves):
    f = Fig(1000, 640)
    series, at = [], {}
    for k, colr in zip(FIG_KEYS, KEY_COLORS):
        d = curves[(curves.c_model_rule == RULE) & (curves.task == k[0]) & (curves.subgroup == k[1])
                   & (curves.language == k[2])]
        if d.empty:
            continue
        q = num(d["volume_q_per_month"]).to_numpy()
        c = np.fmin(num(d["cps_C_base"]).to_numpy(), num(d["cps_C_low"]).to_numpy())
        allopt = np.fmin(c, np.fmin(num(d["cps_A1_cheapest"]).to_numpy(), num(d["cps_A1_bls"]).to_numpy()))
        prem = c / allopt
        ok = np.isfinite(prem)
        series.append((k, colr, q[ok], prem[ok]))
        at[k] = {v: float(np.interp(math.log10(v), np.log10(q[ok]), prem[ok])) for v in (1e5, 1e7)}
    lo5, hi5 = min(a[1e5] for a in at.values()), max(a[1e5] for a in at.values())
    lo7, hi7 = min(a[1e7] for a in at.values()), max(a[1e7] for a in at.values())
    f.title(f"Keeping data in Bangladesh costs {lo5:.0f}-{hi5:.0f}x the cheapest option at 100k tasks/month and "
            f"{lo7:.1f}-{hi7:.1f}x at 10M",
            "Four headline tasks. Premium = best C box cost per success / unconstrained cheapest option, equal quality "
            "(C = best-pass model, A1 pass = best local pass rate, thinking off), base inputs, 2 Nov 2026. Log scales.")
    f.legend([(kname(k) + f" ({KEY_DESC.get(k[0], '')})", c) for k, c, _, _ in series], 82, line=True)
    ymax = max(float(np.max(s[3])) for s in series)
    p = Panel(f, 96, 112, 860, 572, (1e3, 1e8), (0.5, decades(1, ymax)[-1]))
    p.axes(decades(1e3, 1e8), [v for v in decades(1, ymax)], fmt_q, lambda v: f"{v:,.0f}x",
           "Monthly tasks (log scale)", "Residency premium (x, log scale)", ytitle_dx=58)
    f.dashed(p.x0, p.x1, p.Y(1.0), INK2, 1.25)
    f.text(p.x0 + 8, p.Y(1.0) - 6, "1x: no premium (a C box is already the cheapest option)", 9, INK2, anchor="ls")
    ends = []
    for k, colr, q, pr in series:
        f.line([(p.X(a), p.Y(max(b, 0.5))) for a, b in zip(q, pr)], colr, 2.0)
        ends.append((p.Y(max(pr[-1], 0.5)), (k, colr, pr[-1])))
    for y, (k, colr, v) in place_labels(ends, p.y0 + 6, p.y1 - 18, 14):
        f.line([(p.x1 + 6, y), (p.x1 + 16, y)], colr, 2.0)
        f.text(p.x1 + 20, y, f"{kname(k)} {v:.2g}x", 9.5, INK2, anchor="lm")
    return f, f.save("fig_rq3_residency_premium.png"), at


def main():
    def main_variant(df):      # main case only: C rule best_pass, think_basis think_false_only
        return df[(df["c_model_rule"] == RULE) & (df["think_basis"] == THINK)].copy()
    curves, be, grid, sob = (main_variant(read("feasibility_cost_curves.csv")), read("feasibility_breakeven.csv"),
                             main_variant(read("feasibility_map_grid.csv")), main_variant(read("sobol_indices.csv")))
    be = be[(be["think_basis"] == THINK) | (be["think_basis"] == "n/a")].copy()
    out = []
    f1, p1 = fig_cost_vs_volume(curves, be)
    f2, p2, rep = fig_map(grid)
    f3, p3, _ = fig_sobol(sob)
    f4, p4, at = fig_residency(curves)
    for f, p in ((f1, p1), (f2, p2), (f3, p3), (f4, p4)):
        bad = f.collisions()
        out.append(f"{p.name}: {f.img.width}x{f.img.height} px; text collisions/clipping: {len(bad)}"
                   + (f" {bad[:4]}" if bad else ""))
    for r in rep:
        out.append("NOTE " + r)
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
