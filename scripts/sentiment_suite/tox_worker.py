"""Model-inference worker. Runs ONLY in D:\\SNA_gt\\tox_venv (python -I). CPU only, 2 threads, BELOW_NORMAL priority.

    tox_venv/Scripts/python.exe -I scripts/sentiment_suite/tox_worker.py <model> serve
        stdin lines "<in.jsonl>\t<out.csv>"  -> scores, writes out.csv atomically, prints "DONE <out> <n> <seconds>"
        stdin "QUIT" -> exit
    ... <model> selftest    one tiny forward pass
    ... <model> bench <in.jsonl> <out.csv> <time_limit_s>

model: toxicity (Detoxify original-small) | roberta (cardiffnlp/twitter-roberta-base-sentiment-latest)
Each reply is truncated to the first 512 tokens of the model's tokenizer. Batches are formed by token length.
"""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "2"
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import csv
import ctypes
import json
import re
import sys
import time

try:
    k = ctypes.windll.kernel32
    k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)   # BELOW_NORMAL
except Exception:
    pass

import torch  # noqa: E402

torch.set_num_threads(2)
torch.set_num_interop_threads(1)
assert not torch.cuda.is_available() or os.environ["CUDA_VISIBLE_DEVICES"] == ""
DEV = torch.device("cpu")
MAXLEN = 512
TOK_BUDGET = 8192     # padded tokens per batch
MAXB = 64
ROBERTA_ID = "cardiffnlp/twitter-roberta-base-sentiment-latest"


class Model:
    def __init__(self, name):
        self.name = name
        if name == "toxicity":
            from detoxify import Detoxify
            d = Detoxify("original-small", device="cpu")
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
        self.model.to(DEV)

    def prep(self, t):
        if self.name == "roberta":   # preprocessing recommended on the model card
            t = " ".join("@user" if w.startswith("@") and len(w) > 1 else ("http" if w.startswith("http") else w)
                         for w in t.split(" "))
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


def read_jsonl(path):
    ids, texts = [], []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            ids.append(r["comment_id"])
            texts.append(r["text"])
    return ids, texts


def write_csv(path, cols, ids, scores, ntok):
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["comment_id"] + cols + ["ntok", "truncated"])
        for c, s, n in zip(ids, scores, ntok):
            w.writerow([c] + [f"{x:.6g}" for x in s] + [n, int(n > MAXLEN)])
    os.replace(tmp, path)


def main():
    name, mode = sys.argv[1], sys.argv[2]
    t0 = time.time()
    m = Model(name)
    load_s = time.time() - t0
    if mode == "selftest":
        s, n = m.score(["This is a perfectly friendly sentence.", "You are an idiot and I hate you."])
        print(json.dumps({"model": name, "cols": m.cols, "scores": s, "ntok": n, "torch": torch.__version__,
                          "threads": torch.get_num_threads(), "cuda_available": torch.cuda.is_available(),
                          "load_s": round(load_s, 1)}))
        return
    if mode == "bench":
        ids, texts = read_jsonl(sys.argv[3])
        limit = float(sys.argv[5])
        done, scores, ntok = 0, [], []
        t1 = time.time()
        step = 200
        while done < len(texts) and time.time() - t1 < limit:
            s, n = m.score(texts[done:done + step])
            scores += s
            ntok += n
            done += len(s)
        el = time.time() - t1
        write_csv(sys.argv[4], m.cols, ids[:done], scores, ntok)
        print(json.dumps({"model": name, "n": done, "seconds": el, "ms_per_reply": 1000 * el / max(done, 1),
                          "load_s": round(load_s, 1), "cols": m.cols}), flush=True)
        return
    print(f"READY {name} {load_s:.1f}", flush=True)
    for line in sys.stdin:
        line = line.strip()
        if not line or line == "QUIT":
            break
        inp, outp = line.split("\t")
        t1 = time.time()
        ids, texts = read_jsonl(inp)
        s, n = m.score(texts)
        write_csv(outp, m.cols, ids, s, n)
        print(f"DONE {outp} {len(ids)} {time.time() - t1:.1f}", flush=True)


if __name__ == "__main__":
    main()
