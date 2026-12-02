"""Quantization check on the same 2,000 replies: int8+128 tokens vs unquantized (suite fp32/512 reference; also own fp32/128, fp32/512)."""
import glob, sys, json, pandas as pd, numpy as np
from scipy.stats import spearmanr, pearsonr
W = r"D:\sentiment_B_e298552ea126\work"
model = sys.argv[1]
cols = ["negative", "neutral", "positive"] if model == "roberta" else ["toxicity"]
ref = pd.concat([pd.read_csv(f) for f in glob.glob(rf"D:\SNA_gt\sentiment_suite\scores\{model}\chunk_*.csv")])
ids = pd.read_parquet(W + r"\bench_2000.parquet", columns=["comment_id"])
ref = ids.merge(ref, on="comment_id")
out = {}
for f in sorted(glob.glob(W + rf"\bench_{model}_*.csv")):
    d = ref.merge(pd.read_csv(f), on="comment_id", suffixes=("_ref", ""))
    r = {"n": len(d)}
    if model == "roberta":
        a, b = d[[c + "_ref" for c in cols]].to_numpy().argmax(1), d[cols].to_numpy().argmax(1)
        r["class_agreement"] = float((a == b).mean())
        r["pearson_p_disagree(neg)"] = float(pearsonr(d.negative_ref, d.negative)[0])
        r["spearman_p_disagree(neg)"] = float(spearmanr(d.negative_ref, d.negative)[0])
        w0 = (d.positive_ref - d.negative_ref) * (1 - d.neutral_ref); w1 = (d.positive - d.negative) * (1 - d.neutral)
        r["pearson_soft_weight"] = float(pearsonr(w0, w1)[0])
        r["mean_abs_diff_neg"] = float((d.negative_ref - d.negative).abs().mean())
    else:
        r["hard_agreement(tox>0.5)"] = float(((d.toxicity_ref > .5) == (d.toxicity > .5)).mean())
        r["pearson_toxicity"] = float(pearsonr(d.toxicity_ref, d.toxicity)[0])
        r["spearman_toxicity"] = float(spearmanr(d.toxicity_ref, d.toxicity)[0])
        r["mean_abs_diff"] = float((d.toxicity_ref - d.toxicity).abs().mean())
    r["share_truncated"] = float(d.truncated.mean())
    out[f.split("\\")[-1]] = r
print(json.dumps(out, indent=1))
json.dump(out, open(W + rf"\..\quant_check_{model}.json", "w"), indent=1)
