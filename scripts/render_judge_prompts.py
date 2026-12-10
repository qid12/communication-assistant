#!/usr/bin/env python3
"""Render evals/judge/judge-prompt.md for every batch of a judge tag.

  python3 scripts/render_judge_prompts.py --judge-dir RUN/judge-<tag> --inputs-run <run name under evals/runs> \
      [--template evals/judge/intent-judge-prompt.md]
Writes <judge-dir>/prompts/<batch>.md (the text after the template's '---').
"""
import argparse, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parent.parent
CASES = {"beizha": "chengchuan-beizha-fire", "hengyue": "hengyue-delivery-payment"}
ap = argparse.ArgumentParser()
ap.add_argument("--judge-dir", required=True)
ap.add_argument("--inputs-run", required=True)
ap.add_argument("--template", default="evals/judge/judge-prompt.md")
a = ap.parse_args()
jd = (ROOT / a.judge_dir).resolve()
tmpl = (ROOT / a.template).read_text().split("\n---\n", 1)[1].strip()
(jd / "prompts").mkdir(exist_ok=True)
for b in sorted((jd / "batches").iterdir()):
    scen = b.name.split(".")[0]
    cids = sorted(p.stem for p in b.glob("C*.md"))
    vals = {"repo": str(ROOT), "scenario": scen, "case": CASES[scen.split("-")[0]],
            "run": a.inputs_run, "batch_dir": str(b), "n": str(len(cids)),
            "cids": "、".join(cids), "result_path": str(jd / "results" / f"{b.name}.json")}
    text = re.sub(r"\{(repo|scenario|case|run|batch_dir|n|cids|result_path)\}", lambda m: vals[m.group(1)], tmpl)
    (jd / "prompts" / f"{b.name}.md").write_text(text + "\n")
    print(jd / "prompts" / f"{b.name}.md")
