#!/usr/bin/env python3
"""Assemble the model input for a scenario: user request plus visible sources in order.

Usage: python3 scripts/build_prompt.py evals/scenarios/<scenario>.md [-o out.md]

The output contains only what the executor may see: the caller, the cutoff,
the delivery format, the user request and the listed sources. Reviewer
expectations and the case's reviewer/ directory are never included.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_case import load_yaml, table_value  # noqa: E402


def build(scenario: Path) -> str:
    root = Path(__file__).resolve().parent.parent
    text = scenario.read_text(encoding="utf-8")
    case_link = re.search(r"\(\.\./\.\./datasets/cases/([\w-]+)/\)", text)
    if not case_link:
        raise SystemExit(f"{scenario}: no case link found")
    case_dir = root / "datasets" / "cases" / case_link.group(1)
    case = load_yaml(case_dir / "case.yaml")
    sources = {s["id"]: s for s in case["sources"]}

    visible = re.findall(r"`([A-Z]+-\d+)`", table_value(text, "可见资料及顺序") or "")
    request = re.search(r"## 用户请求\s*\n(.*?)\n## ", text, re.S)
    if not request:
        raise SystemExit(f"{scenario}: no 用户请求 section")
    request_text = "\n".join(l.lstrip("> ").rstrip() for l in request.group(1).strip().splitlines())

    parts = [
        "# 任务输入",
        "",
        f"- 调用者：{table_value(text, '调用者')}",
        f"- 当前时间（资料截止）：{table_value(text, '资料截止')}",
        f"- 交付形式：{table_value(text, '交付形式') or '邮件'}",
        "",
        "## 用户请求",
        "",
        request_text,
        "",
        "## 可用资料",
        "",
    ]
    for sid in visible:
        src = sources[sid]
        body = (case_dir / src["path"]).read_text(encoding="utf-8").strip()
        parts += [f"<source id=\"{sid}\" type=\"{src['type']}\" recorded_at=\"{src['recorded_at']}\">",
                  body, "</source>", ""]
    return "\n".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenario", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    out = build(args.scenario)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(out, encoding="utf-8")
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
