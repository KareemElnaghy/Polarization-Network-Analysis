"""Silver sides per user (W7 rule), hashed user ids only. Runs on Windows. POST-FREEZE, EXPLORATORY. usage: gcn_silver.py <activity.parquet> <out.parquet>"""
import hashlib, sys
import pandas as pd

REP = {"The_Donald", "Republican", "Conservative", "HillaryForPrison", "trump"}
DEM = {"hillaryclinton", "SandersForPresident", "democrats", "Liberal", "BernieSanders"}
a = pd.read_parquet(sys.argv[1], columns=["author", "subreddit", "n_comments"])
a = a[a.subreddit.isin(REP | DEM)]
n = a.assign(side=a.subreddit.isin(REP).map({True: "r", False: "d"})).groupby(["author", "side"]).n_comments.sum().unstack(fill_value=0)
s = pd.Series(index=n.index, dtype=float)
s[(n.r >= 5) & (n.d == 0)] = 1.0
s[(n.d >= 5) & (n.r == 0)] = 0.0
s = s.dropna()
pd.DataFrame({"uid": [int(hashlib.sha1(str(u).encode()).hexdigest()[:15], 16) for u in s.index], "silver": s.to_numpy()}).to_parquet(sys.argv[2], index=False)
print("silver users: rep", int((s == 1).sum()), "dem", int((s == 0).sum()))
