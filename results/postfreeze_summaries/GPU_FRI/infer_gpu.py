"""GPU VARIANT (Josh 2026-12-02, Friday GPU plan): same loading, preprocessing, batching and outputs as infer.py, fp32, NO quantization.
cuda when INFER_DEVICE=cuda (default cpu, for the equivalence test). Needs CUDA torch + transformers (vllm-env); detoxify via PYTHONPATH
from tox_venv site-packages. HFCACHE sets the model cache. Original docstring follows.
Sentiment-B inference worker (post-freeze, exploratory, not part of the frozen results; GT package sha256 e298552ea126...).
Runs ONLY in D:\\SNA_gt\\tox_venv (python -I). CPU only, BELOW_NORMAL priority, no downloads (HF_HUB_OFFLINE=1, cache D:\\SNA_gt\\hf_cache).
Model loading and preprocessing copied from scripts/sentiment_suite/tox_worker.py (unchanged logic); added: max length, int8 dynamic
quantization switch, thread count.

  python -I infer.py <model> <maxlen> <quant 0|1> <threads> bench <in.jsonl> <out.csv> [time_limit_s]
  python -I infer.py <model> <maxlen> <quant 0|1> <threads> score <in.jsonl> <out.csv>
in.jsonl: {comment_id, text} per line (tox_venv has no pandas/pyarrow). out.csv: comment_id + model columns + ntok (untruncated tokens) + truncated flag.
model: roberta (cardiffnlp/twitter-roberta-base-sentiment-latest: negative, neutral, positive) |
       toxicity (Detoxify original-small: toxicity, severe_toxicity, obscene, threat, insult, identity_attack)
"""
import os
import sys

MODEL, MAXLEN, QUANT, THREADS = sys.argv[1], int(sys.argv[2]), sys.argv[3] in ("1", "2"), int(sys.argv[4])
QMODE = {"1": "all", "2": "ffn"}.get(sys.argv[3], "none")
DEVNAME = os.environ.get("INFER_DEVICE", "cpu")
if DEVNAME == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = str(THREADS)
os.environ["TOKENIZERS_PARALLELISM"] = "false"
HFC = os.environ.get("HFCACHE", r"D:\SNA_gt\hf_cache")
os.environ["HF_HOME"] = HFC
os.environ["TORCH_HOME"] = HFC + "/torch"
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import ctypes  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402

try:
    k = ctypes.windll.kernel32
    k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)  # BELOW_NORMAL
except Exception:
    pass

import csv  # noqa: E402
import torch  # noqa: E402

torch.set_num_threads(THREADS)
torch.set_num_interop_threads(1)
DEV = torch.device("cuda" if DEVNAME == "cuda" else "cpu")
TOK_BUDGET = int(os.environ.get("TOK_BUDGET", "8192"))  # CPU value = reference batching; larger only batches more
MAXB = int(os.environ.get("MAXB", "64"))
ROBERTA_ID = "cardiffnlp/twitter-roberta-base-sentiment-latest"


class Model:
    def __init__(self, name):
        self.name = name
        if name == "toxicity":
            from detoxify import Detoxify
            d = Detoxify("original-small", device=DEVNAME)
            self.tok, self.model = d.tokenizer, d.model
            self.cols = list(d.class_names)
            self.act = "sigmoid"
        else:
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            self.tok = AutoTokenizer.from_pretrained(ROBERTA_ID)
            self.model = AutoModelForSequenceClassification.from_pretrained(ROBERTA_ID)
            id2 = self.model.config.id2label
            self.cols = [id2[i].lower() for i in range(len(id2))]
            self.act = "softmax"
        self.model.eval()
        if QUANT and QMODE == "all":
            self.model = torch.ao.quantization.quantize_dynamic(self.model, {torch.nn.Linear}, dtype=torch.qint8)
        elif QUANT and QMODE == "ffn":  # only the feed-forward Linear layers of the encoder (attention + classifier stay fp32)
            names = {n for n, mod in self.model.named_modules() if isinstance(mod, torch.nn.Linear) and (".intermediate." in n + "." or ".output.dense" in n) and ".attention." not in n}
            self.model = torch.ao.quantization.quantize_dynamic(self.model, names, dtype=torch.qint8)
        self.model.to(DEV)

    def prep(self, t):
        if self.name == "roberta":  # preprocessing recommended on the model card (as tox_worker.py)
            t = " ".join("@user" if w.startswith("@") and len(w) > 1 else ("http" if w.startswith("http") else w) for w in t.split(" "))
        return t

    @torch.inference_mode()
    def score(self, texts):
        texts = [self.prep(t) if t else " " for t in texts]
        enc = self.tok(texts, truncation=True, max_length=MAXLEN, add_special_tokens=True)
        full_len = [len(x) for x in self.tok(texts, truncation=False, add_special_tokens=True)["input_ids"]]
        lens = [len(x) for x in enc["input_ids"]]
        order = sorted(range(len(texts)), key=lambda i: lens[i])
        out = [None] * len(texts)
        i = 0
        while i < len(order):
            j = i
            while j < len(order) and (j - i + 1) <= MAXB and lens[order[j]] * (j - i + 1) <= TOK_BUDGET:
                j += 1
            j = max(j, i + 1)
            idx = order[i:j]
            batch = self.tok.pad({k: [enc[k][q] for q in idx] for k in enc.keys()}, return_tensors="pt")
            logits = self.model(**{k: v.to(DEV) for k, v in batch.items()})[0]
            p = torch.sigmoid(logits) if self.act == "sigmoid" else torch.softmax(logits, -1)
            for q, row in zip(idx, p.tolist()):
                out[q] = row
            i = j
        return out, full_len


def write(path, cols, ids, scores, ntok):
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["comment_id"] + cols + ["ntok", "truncated", "maxlen", "int8"])
        for c, sc, n in zip(ids, scores, ntok):
            w.writerow([c] + [f"{x:.6g}" for x in sc] + [n, int(n > MAXLEN), MAXLEN, int(QUANT)])
    os.replace(tmp, path)


def read_jsonl(path):
    ids, texts = [], []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            ids.append(r["comment_id"])
            texts.append(r["text"] or "")
    return ids, texts


def main():
    mode, inp, outp = sys.argv[5], sys.argv[6], sys.argv[7]
    t0 = time.time()
    m = Model(MODEL)
    load_s = time.time() - t0
    ids, texts = read_jsonl(inp)
    limit = float(sys.argv[8]) if len(sys.argv) > 8 else 1e18
    t1 = time.time()
    done, scores, ntok = 0, [], []
    step = 512
    while done < len(texts) and time.time() - t1 < limit:
        s, n = m.score(texts[done:done + step])
        scores += s
        ntok += n
        done += len(s)
    el = time.time() - t1
    write(outp, m.cols, ids[:done], scores, ntok)
    print(json.dumps({"model": MODEL, "maxlen": MAXLEN, "int8": QUANT, "threads": THREADS, "n": done, "seconds": round(el, 2),
                      "per_s": round(done / max(el, 1e-9), 2), "load_s": round(load_s, 1)}), flush=True)


if __name__ == "__main__":
    main()
