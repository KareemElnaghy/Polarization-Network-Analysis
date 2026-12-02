"""Read-only forecast: when each week of Pipeline A 20% (events order, one-shot + thinking) should finish."""
import collections, csv, datetime as dt, gzip, json
n, e = collections.Counter(), collections.Counter()
with gzip.open("data/llm_v3/worklist_A_20pct.jsonl.gz", "rt", encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        n[r["week"]] += 1
        e[r["week"]] += r["role"] == "edge"
ev = list(csv.DictReader(open("data/external/events/events_2016.csv", encoding="utf-8-sig")))
t1 = {r["week_start"][:10] for r in ev if int(float(r["tier"])) == 1}
t2 = {r["week_start"][:10] for r in ev if int(float(r["tier"])) == 2} - t1
weeks = sorted(n)
order = [w for w in weeks if w in t1] + [w for w in weeks if w in t2] + [w for w in weeks if w not in t1 | t2]
order.remove("2016-11-07"); order.insert(0, "2016-11-07")
for share in (0.284,):
    for start in (dt.datetime(2026, 11, 28, 2, 35), dt.datetime(2026, 11, 28, 3, 30)):
        t = start
        ends = []
        for w in order:
            sec = (n[w] / 27.5 + e[w] / 67.7 + n[w] * share / 3.05) / 0.92 * 0.955  # 0.955: about 4.5% already labelled in the 5% run
            t += dt.timedelta(seconds=sec)
            ends.append((w, 1 if w in t1 else 2 if w in t2 else 3, t))
            if w in t1 and start.hour == 2: print("  ", w, f"{t:%a %H:%M}", n[w])
        for lim, name in ((dt.datetime(2026, 11, 28, 20, 0), "Sat 20:00"), (dt.datetime(2026, 11, 29, 5, 0), "Sun 05:00")):
            d = [x for x in ends if x[2] <= lim]
            print(f"share {share} start {start:%a %H:%M} by {name}: tier1 {sum(x[1] == 1 for x in d)}/{sum(w in t1 for w in order)}, "
                  f"tier2 {sum(x[1] == 2 for x in d)}/{sum(w in t2 for w in order)}")
        last1 = max(x[2] for x in ends if x[1] == 1)
        last2 = max(x[2] for x in ends if x[1] == 2)
        print(f"   all tier1 {last1:%a %H:%M}, all tier2 {last2:%a %H:%M}, everything {ends[-1][2]:%a %H:%M}")
