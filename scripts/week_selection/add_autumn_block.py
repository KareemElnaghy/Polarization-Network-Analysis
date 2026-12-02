"""Add the autumn (debates -> election) consecutive block to plans.md and replace the recommendation after review of the first run.
usage: .venv/Scripts/python.exe -I scripts/week_selection/add_autumn_block.py"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "results/week_selection/plans.md"
w = pd.read_csv(ROOT / "results/week_selection/week_table.csv", index_col=0)
f = w[~w.partial]
ws = [x for x in f.index if "2016-09-26" <= x <= "2016-11-07"]
full_h = f.loc[ws, "hAB_todo_0.05"].sum()
no_think = ((f.loc[ws, "A_calls_0.05"] / 8.8 + f.loc[ws, "pairs_0.05"] / 15.3) / 3600).sum()
rows = "\n".join(f"| {x} | {f.loc[x, 'group']} | {f.loc[x, 'clarity']} | {f.loc[x, 'events_t12'] if isinstance(f.loc[x, 'events_t12'], str) else ''} | "
                 f"{f.loc[x, 'A_calls_0.05']:,} | {f.loc[x, 'hAB_todo_0.05']:.2f} |" for x in ws)
autumn = f"""### PLAN 4b "autumn block": 5%, 2016-09-26 to 2016-11-07 (7 consecutive weeks, debates to election)

The brief asked for a block around the debates and the election. The script's PLAN 4 picked January to March (highest total clarity among the 11-week blocks that fit). This block is the autumn one:

| Week | Group | Clarity | Tier-1/2 events | A calls | A hours |
|---|---|---|---|---|---|
{rows}

- **Contents:** all three presidential debates, the VP debate and election week. Every event week's week-before is inside the block, so the before/after contrasts come with it.
- **Full setup:** {full_h:.1f} h, {full_h * 1.25:.1f} h with the margin. That fits a 13:00 restart (finish ~Fri 04:00). It does not fit a start now: about 13.2 h usable at 15:30, and less once the labeller is implemented.
- **Without the stance thinking pass:** {no_think:.1f} h, {no_think * 1.25:.1f} h with the margin. That fits a start as late as about 22:00. The cost is stance accuracy, about 73% with the pass and 64% without it (test half, random-200).
"""
md = P.read_text(encoding="utf-8")
head, rest = md.split("## Recommendation", 1)
tail = rest.split("## Colab: comparability", 1)[1]
rec = f"""## Recommendation

**PLAN 4b, the autumn block (2016-09-26 to 2016-11-07) at 5%.** Run it with the full setup only if labelling can start by about 15:00, which is no longer possible. Otherwise run it without the stance thinking pass ({no_think * 1.25:.1f} h with margin).
1. No affordable block gives a usable forecasting (RQ4) test: blocks of 11 weeks or fewer give at most 1 rolling test point. Pipeline B alone already covers all 51 weeks at 5% for RQ4.
2. The pair plans at 5% are thin. Only 19 of 51 weeks pass the 200-per-direction rule, so the baselines sit 15-22 weeks from their events, and one baseline (2016-02-22) serves four pairs.
3. The autumn block holds the strongest events of the year (three debates, VP debate, election), each with its own week-before, in one unbroken run.
4. Plan 2 came out identical to Plan 1, because no pair could be upgraded to 20% within the budget. Plan 3 fits only 1 pair, and even the 2 HIGH + 2 MEDIUM minimum at 20% costs 49 h (61 h with margin). 20% needs Colab or a rented GPU.
5. Realistic start: the new labeller still has to be added to the labelling code and smoke-tested (about 1-2 h), so labelling starts around 17:00-17:30, not 13:00.

"""
P.write_text(head + autumn + "\n" + rec + "## Colab: comparability" + tail, encoding="utf-8")
print("updated", P)
