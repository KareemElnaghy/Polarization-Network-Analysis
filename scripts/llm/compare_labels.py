"""Before/after of two label files (columns comment_id, agreement, emotional_charge, hostility, personal_attack) written by eval_prompt.py: transition tables
and example edges with their text. usage: python scripts/llm/compare_labels.py OLD.csv NEW.csv [--n 4]"""
import argparse
import sys
import textwrap

import pandas as pd

sys.path.insert(0, ".")
from src.algorithms.llm.data import load_shared

ap = argparse.ArgumentParser()
ap.add_argument("old")
ap.add_argument("new")
ap.add_argument("--n", type=int, default=4)
ap.add_argument("--seed", type=int, default=3)
ap.add_argument("--full", action="store_true", help="print the full text the model saw (clipped at 1200 chars) instead of a shortened version")
a = ap.parse_args()
E = load_shared(0.05).set_index("comment_id")
o, n = pd.read_csv(a.old).set_index("comment_id"), pd.read_csv(a.new).set_index("comment_id")
j = o.join(n, lsuffix="_old", rsuffix="_new", how="inner").dropna(subset=["agreement_old", "agreement_new"])
print(f"{len(j)} edges present in both")
for f in ("agreement", "emotional_charge", "hostility", "personal_attack"):
    print(f"--- {f}: rows = old, columns = new")
    print(pd.crosstab(j[f + "_old"], j[f + "_new"]).to_string())
sh = (lambda t, w: str(t)[:1200].replace(chr(10), " ")) if a.full else (lambda t, w: textwrap.shorten(str(t).replace(chr(10), " "), w))
def show(df, title):
    print(f"=== {title} ({len(df)} edges)")
    for cid, r in df.iterrows():
        print(f"PARENT: {sh(E.loc[cid, 'parent'], 200)}")
        print(f"REPLY : {sh(E.loc[cid, 'body'], 300)}")
        print(f"  old: {r.agreement_old} / {r.emotional_charge_old} / {r.hostility_old} / attack={r.personal_attack_old}   (p_agree {r.get('p_agree_old', float('nan')):.2f}, p_disagree {r.get('p_disagree_old', float('nan')):.2f})")
        print(f"  new: {r.agreement_new} / {r.emotional_charge_new} / {r.hostility_new} / attack={r.personal_attack_new}   (p_agree {r.get('p_agree_new', float('nan')):.2f}, p_disagree {r.get('p_disagree_new', float('nan')):.2f})")
        print()
sw = j[j.agreement_old != j.agreement_new]
print(f"agreement label changed on {len(sw)} of {len(j)} edges ({len(sw) / len(j):.0%})")
for (x, y), g in sw.groupby(["agreement_old", "agreement_new"]):
    print(f"  {x} -> {y}: {len(g)}")
show(j[(j.agreement_old == "disagree") & (j.agreement_new == "agree")].sample(a.n, random_state=a.seed), "agreement: disagree (old) -> agree (new)")
show(j[(j.agreement_old == "agree") & (j.agreement_new == "disagree")].sample(min(2, len(j[(j.agreement_old == "agree") & (j.agreement_new == "disagree")])), random_state=a.seed), "agreement: agree (old) -> disagree (new)")
h = j[(j.emotional_charge_old == "high") & (j.emotional_charge_new != "high")]
show(h.sample(min(a.n, len(h)), random_state=a.seed), "emotional charge: high (old) -> not high (new)")
s = j[(j.hostility_old == "strong") & (j.hostility_new == "none")]
show(s.sample(min(3, len(s)), random_state=a.seed), "hostility: strong (old) -> none (new)")
