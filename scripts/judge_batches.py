#!/usr/bin/env python3
"""Prepare anonymised judge batches and aggregate judge results.

  python3 scripts/judge_batches.py prepare --run RUN_DIR --labels sonnet haiku ... \
      [--runs 1 2 3] [--scenarios ...] [--tag main] [--per-run] [--src intent --suffix .table]
  python3 scripts/judge_batches.py aggregate --run RUN_DIR [--tag main] [--intent]

prepare: for each scenario (and each run index with --per-run, otherwise one batch
per scenario holding all runs) copy RUN_DIR/outputs/<scenario>.<label>.r<N>.md to
RUN_DIR/judge-<tag>/batches/<batch>/<ID>.md under shuffled IDs (C01, C02, ...).
The ID -> (label, run) key goes to RUN_DIR/judge-<tag>/keys/<batch>.json, which the
judge is never pointed at. Judges write RUN_DIR/judge-<tag>/results/<batch>.json.

aggregate: join results with keys and write scores.csv and a per-label summary.
"""
import argparse
import csv
import json
import pathlib
import random
import shutil
import statistics

DIMS = ["goal", "facts", "audience", "action"]
INTENT_DIMS = ["audience", "outcome", "why", "boundary", "message", "questions"]


def prepare(a):
    run = pathlib.Path(a.run)
    base = run / f"judge-{a.tag}"
    outs = run / a.src
    scenarios = a.scenarios or sorted({p.name.split(".")[0] for p in outs.glob(f"*{a.suffix}.md")})
    rng = random.Random(a.seed)
    made = []
    for s in scenarios:
        groups = [[r] for r in a.runs] if a.per_run else [a.runs]
        for runs in groups:
            batch = s + (f".r{runs[0]}" if a.per_run else "")
            items = [(lab, r) for lab in a.labels for r in runs
                     if (outs / f"{s}.{lab}.r{r}{a.suffix}.md").exists()]
            missing = [(lab, r) for lab in a.labels for r in runs
                       if not (outs / f"{s}.{lab}.r{r}{a.suffix}.md").exists()]
            if missing:
                print(f"WARN {batch}: missing {missing}")
            rng.shuffle(items)
            bdir = base / "batches" / batch
            if bdir.exists():
                shutil.rmtree(bdir)
            bdir.mkdir(parents=True)
            key = {}
            for i, (lab, r) in enumerate(items, 1):
                cid = f"C{i:02d}"
                shutil.copy(outs / f"{s}.{lab}.r{r}{a.suffix}.md", bdir / f"{cid}.md")
                key[cid] = {"label": lab, "run": r}
            (base / "keys").mkdir(parents=True, exist_ok=True)
            (base / "keys" / f"{batch}.json").write_text(json.dumps(key, indent=1))
            made.append((batch, len(items)))
    (base / "results").mkdir(parents=True, exist_ok=True)
    for b, n in made:
        print(f"{b}: {n} candidates")


def aggregate(a):
    run = pathlib.Path(a.run)
    base = run / f"judge-{a.tag}"
    dims = INTENT_DIMS if a.intent else DIMS
    rows = []
    for res in sorted((base / "results").glob("*.json")):
        batch = res.stem
        key = json.loads((base / "keys" / f"{batch}.json").read_text())
        data = json.loads(res.read_text())
        scen = batch.split(".")[0]
        for c in data["candidates"]:
            k = key[c["id"]]
            tot = sum(int(c[d]) for d in dims)
            rows.append({"scenario": scen, "label": k["label"], "run": k["run"],
                         **{d: int(c[d]) for d in dims}, "total": tot,
                         "key_failures": "；".join(c.get("key_failures") or []),
                         "notes": c.get("notes", "")})
    with open(base / "scores.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    labels = sorted({r["label"] for r in rows})
    scen = sorted({r["scenario"] for r in rows})
    print(f"label\tmean/{2 * len(dims)}\tsd\tn\tkey_fail_rate")
    for lab in labels:
        t = [r["total"] for r in rows if r["label"] == lab]
        kf = sum(1 for r in rows if r["label"] == lab and r["key_failures"])
        sd = statistics.pstdev(t) if len(t) > 1 else 0
        print(f"{lab}\t{statistics.mean(t):.2f}\t{sd:.2f}\t{len(t)}\t{kf}/{len(t)}")
    print()
    print("scenario\t" + "\t".join(labels))
    for s in scen:
        cells = []
        for lab in labels:
            t = [r["total"] for r in rows if r["label"] == lab and r["scenario"] == s]
            cells.append(f"{statistics.mean(t):.1f}" if t else "-")
        print(s + "\t" + "\t".join(cells))


def compare(a):
    """Compare judge scores.csv (run 1 rows) with a manual-score CSV."""
    def load(p):
        with open(p) as f:
            return {(r["scenario"], r["label"]): r for r in csv.DictReader(f)
                    if str(r.get("run", "1")) == "1"}
    judge = load(pathlib.Path(a.run) / f"judge-{a.tag}" / "scores.csv")
    manual = load(a.manual)
    keys = sorted(set(judge) & set(manual))
    print(f"pairs: {len(keys)}")
    for d in DIMS:
        ex = sum(judge[k][d] == manual[k][d] for k in keys)
        print(f"{d}: exact {ex}/{len(keys)}")
    jt = [int(judge[k]["total"]) for k in keys]
    mt = [int(manual[k]["total"]) for k in keys]
    mae = statistics.mean(abs(x - y) for x, y in zip(jt, mt))
    within1 = sum(abs(x - y) <= 1 for x, y in zip(jt, mt))
    def pearson(x, y):
        mx, my = statistics.mean(x), statistics.mean(y)
        sx = sum((a - mx) ** 2 for a in x) ** .5
        sy = sum((b - my) ** 2 for b in y) ** .5
        return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy) if sx and sy else float("nan")
    r = pearson(jt, mt)
    print(f"total: MAE {mae:.2f}, within 1: {within1}/{len(keys)}, pearson {r:.2f}")
    kf_both = sum(bool(judge[k]["key_failures"]) and bool(manual[k]["key_failures"]) for k in keys)
    kf_j = sum(bool(judge[k]["key_failures"]) for k in keys)
    kf_m = sum(bool(manual[k]["key_failures"]) for k in keys)
    print(f"key failures: judge {kf_j}, manual {kf_m}, both {kf_both}")
    for lab in sorted({k[1] for k in keys}):
        ks = [k for k in keys if k[1] == lab]
        print(f"{lab}: judge mean {statistics.mean(int(judge[k]['total']) for k in ks):.2f}, "
              f"manual mean {statistics.mean(int(manual[k]['total']) for k in ks):.2f}")
    print("\ndisagreements (|diff| >= 2 or key-failure mismatch):")
    for k in keys:
        dj, dm = int(judge[k]["total"]), int(manual[k]["total"])
        if abs(dj - dm) >= 2 or bool(judge[k]["key_failures"]) != bool(manual[k]["key_failures"]):
            print(f"{k[0]} {k[1]}: judge {dj} [{judge[k]['key_failures']}] vs manual {dm} "
                  f"[{manual[k]['key_failures']}]")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--run", required=True)
    p.add_argument("--labels", nargs="+", required=True)
    p.add_argument("--runs", nargs="+", type=int, default=[1, 2, 3])
    p.add_argument("--scenarios", nargs="*")
    p.add_argument("--tag", default="main")
    p.add_argument("--per-run", action="store_true")
    p.add_argument("--seed", type=int, default=20261207)
    p.add_argument("--src", default="outputs", help="directory under RUN_DIR holding candidates")
    p.add_argument("--suffix", default="", help="file-name suffix before .md, e.g. .table")
    g = sub.add_parser("aggregate")
    g.add_argument("--run", required=True)
    g.add_argument("--tag", default="main")
    g.add_argument("--intent", action="store_true", help="score with the intent-v1 dimensions")
    c = sub.add_parser("compare")
    c.add_argument("--run", required=True)
    c.add_argument("--tag", default="calib")
    c.add_argument("--manual", required=True)
    a = ap.parse_args()
    {"prepare": prepare, "aggregate": aggregate, "compare": compare}[a.cmd](a)


if __name__ == "__main__":
    main()
