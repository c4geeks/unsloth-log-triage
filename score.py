import json, re

FIELDS = ("service", "category", "severity")


def parse(text):
    text = text.strip()
    json_only = False
    try:
        obj = json.loads(text)
        json_only = isinstance(obj, dict)
    except ValueError:
        m = re.search(r"\{.*?\}", text, re.S)
        if not m:
            return None, False
        try:
            obj = json.loads(m.group(0))
        except ValueError:
            return None, False
    return (obj if isinstance(obj, dict) else None), json_only


def score(rows, outputs):
    stats = {}
    preds = []
    for r, out in zip(rows, outputs):
        gold = json.loads(r["conversations"][2]["content"])
        obj, json_only = parse(out)
        hit = {f: bool(obj) and str(obj.get(f, "")).strip().lower() == gold[f].lower() for f in FIELDS}
        for split in (r["split"], "all"):
            s = stats.setdefault(split, {"n": 0, "json_only": 0, "exact": 0, **{f: 0 for f in FIELDS}})
            s["n"] += 1
            s["json_only"] += json_only
            s["exact"] += all(hit.values())
            for f in FIELDS:
                s[f] += hit[f]
        preds.append({"line": r["conversations"][1]["content"], "gold": gold, "output": out,
                      "split": r["split"], "exact": all(hit.values())})
    return stats, preds


def report(label, stats):
    print(f"{label}")
    print(f"{'split':<12}{'n':>5}{'json-only':>11}{'service':>9}{'category':>10}{'severity':>10}{'exact':>8}")
    for split in ("test-seen", "test-unseen", "all"):
        s = stats[split]
        pct = lambda k: f"{100 * s[k] / s['n']:.1f}%"
        print(f"{split:<12}{s['n']:>5}{pct('json_only'):>11}{pct('service'):>9}"
              f"{pct('category'):>10}{pct('severity'):>10}{pct('exact'):>8}")
