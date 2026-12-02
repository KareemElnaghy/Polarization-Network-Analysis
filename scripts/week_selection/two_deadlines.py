"""Two-phase plan: 5% consecutive block until Fri 08:00, then 20% work until Fri 20:00 or Sat 20:00. Read-only, CPU-only, uses week_table.csv.
usage: .venv/Scripts/python.exe -I scripts/week_selection/two_deadlines.py"""
import os
os.environ["CUDA_VISIBLE_DEVICES"] = ""
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
w = pd.read_csv(ROOT / "results/week_selection/week_table.csv", index_col=0)
f = w[~w.partial]
full = list(f.index)
MARGIN = 1.25
START = datetime(2026, 11, 26, 17, 30)
D5 = datetime(2026, 11, 27, 8, 0)
D20 = {"Fri 20:00": datetime(2026, 11, 27, 20, 0), "Sat 20:00": datetime(2026, 11, 28, 20, 0)}
S = {"A1": 8.8, "A2": 1.83, "A3": 15.3, "B": 14.4}
ESC = 0.31


def hrs(week, rate, thinking):
    c, p = f.loc[week, f"A_calls_{rate}"], f.loc[week, f"pairs_{rate}"]
    a = c / S["A1"] + p / S["A3"] + (ESC * c / S["A2"] if thinking else 0)
    b = 0 if rate == "0.05" else p / S["B"] * (1 - 0.13)
    return (a + b) / 3600


out = []
for thinking in (True, False):
    tag = "full setup" if thinking else "no stance thinking"
    h5 = pd.Series({x: hrs(x, "0.05", thinking) for x in full})
    h20 = pd.Series({x: hrs(x, "0.2", thinking) for x in full})
    budget5 = (D5 - START).total_seconds() / 3600 / MARGIN
    # longest 5% block that fits, preferring blocks that contain the autumn events (debates 09-26..10-17, election 11-07), then clarity
    best = None
    for L in range(len(full), 1, -1):
        cands = []
        for i in range(len(full) - L + 1):
            ws = full[i:i + L]
            if h5[ws].sum() <= budget5:
                autumn = sum(x in ws for x in ("2016-09-26", "2016-10-03", "2016-10-17", "2016-11-07"))
                cands.append((autumn, f.loc[ws, "clarity"].sum(), -h5[ws].sum(), ws))
        if cands:
            best = max(cands, key=lambda c: c[:3]); break
    ws5 = best[3]
    used5 = h5[ws5].sum() * MARGIN
    print(f"\n=== {tag} ===")
    print(f"PHASE 1 (5%, Thu 17:30 -> Fri 08:00, usable {budget5:.1f} h): {len(ws5)} consecutive weeks {ws5[0]} .. {ws5[-1]}, {h5[ws5].sum():.1f} h "
          f"({used5:.1f} with margin) -> finish ~{START + timedelta(hours=used5):%a %H:%M}; rolling test points (8-week start) {max(0, len(ws5) - 10)}")
    print(f"   whole 5% tier (51 weeks) would need {h5.sum():.1f} h ({h5.sum() * MARGIN:.1f} with margin)")
    for name, dl in D20.items():
        b20 = (dl - D5).total_seconds() / 3600 / MARGIN
        # option X: 20% event weeks (with their week before), highest clarity first, same rate within a pair
        ev = [x for x in sorted(full, key=lambda x: -f.loc[x, "clarity"]) if f.loc[x, "group"] in ("HIGH", "MEDIUM")]
        chosen, cost = [], 0.0
        for x in ev:
            i = full.index(x)
            pair = [x] + ([full[i - 1]] if i > 0 else [])
            add = sum(h20[y] for y in pair if y not in chosen)
            if cost + add <= b20:
                chosen += [y for y in pair if y not in chosen]; cost += add
        # option Y: extend the 5% block instead (for more forecasting test points)
        ext, c2 = list(ws5), 0.0
        while True:
            i0, i1 = full.index(ext[0]), full.index(ext[-1])
            opts = [y for y in ((full[i0 - 1] if i0 > 0 else None), (full[i1 + 1] if i1 + 1 < len(full) else None)) if y]
            opts = [y for y in opts if c2 + h5[y] <= b20]
            if not opts:
                break
            y = min(opts, key=lambda y: h5[y])
            ext = sorted(ext + [y]); c2 += h5[y]
        print(f"PHASE 2 until {name} (Fri 08:00 -> {name}, usable {b20:.1f} h):")
        print(f"   X) 20% event weeks + their week before: {len(chosen)} weeks, {cost:.1f} h ({cost * MARGIN:.1f} with margin): "
              + ", ".join(f"{y} ({f.loc[y, 'group']})" for y in sorted(chosen)))
        print(f"   Y) extend the 5% block instead: {len(ext)} consecutive weeks {ext[0]} .. {ext[-1]}, rolling test points {max(0, len(ext) - 10)}")
        out.append({"setup": tag, "deadline_20": name, "p5_weeks": f"{ws5[0]}..{ws5[-1]}", "p5_n": len(ws5), "p5_tests": max(0, len(ws5) - 10),
                    "p20_weeks": ";".join(sorted(chosen)), "p20_hours": round(cost, 1), "ext5_weeks": f"{ext[0]}..{ext[-1]}", "ext5_n": len(ext),
                    "ext5_tests": max(0, len(ext) - 10)})
    print(f"   one average 20% week: {h20.mean():.1f} h; election week 2016-11-07 at 20%: {h20['2016-11-07']:.1f} h; whole 20% tier {h20.sum():.0f} h")
pd.DataFrame(out).to_csv(ROOT / "results/week_selection/two_deadlines.csv", index=False)
