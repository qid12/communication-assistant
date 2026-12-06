#!/usr/bin/env python3
"""Consistency checks for a case directory.

Usage: python3 scripts/check_case.py datasets/cases/<case-id> [--scenarios evals/scenarios]

Checks
  - case.yaml: unique source IDs, files exist, header line matches ID,
    recorded_at is ISO 8601 with offset, visible_to uses declared roles
  - scenarios that reference the case: visible IDs exist, every visible source
    was recorded no later than the cutoff and is visible to the caller
  - amounts written as "X 万" or "¥X,XXX,XXX" appear in reviewer/fact-ledger.yaml
    canonical_numbers (only when the ledger exists)

Uses PyYAML when installed; otherwise falls back to a parser for the small
YAML subset used in case files.
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None


# ---------------------------------------------------------------- YAML subset
def _scalar(text: str):
    text = text.strip()
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        return [_scalar(p) for p in inner.split(",")] if inner else []
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d+", text):
        return float(text)
    if text in ("true", "false"):
        return text == "true"
    return text


def _strip_comment(line: str) -> str:
    out, quote = [], None
    for ch in line:
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#":
            break
        out.append(ch)
    return "".join(out).rstrip()


def load_yaml_subset(text: str):
    lines = []
    for raw in text.splitlines():
        line = _strip_comment(raw)
        if line.strip():
            lines.append((len(line) - len(line.lstrip(" ")), line.strip()))

    def parse_block(i: int, indent: int):
        if lines[i][1].startswith("- "):
            return parse_list(i, indent)
        return parse_map(i, indent)

    def parse_map(i: int, indent: int, into: dict | None = None):
        result = into if into is not None else {}
        while i < len(lines) and lines[i][0] == indent and not lines[i][1].startswith("- "):
            key, _, rest = lines[i][1].partition(":")
            rest = rest.strip()
            i += 1
            if rest:
                result[key.strip()] = _scalar(rest)
            elif i < len(lines) and lines[i][0] > indent:
                result[key.strip()], i = parse_block(i, lines[i][0])
            elif i < len(lines) and lines[i][0] == indent and lines[i][1].startswith("- "):
                result[key.strip()], i = parse_list(i, indent)
            else:
                result[key.strip()] = None
        return result, i

    def parse_list(i: int, indent: int):
        result = []
        while i < len(lines) and lines[i][0] == indent and lines[i][1].startswith("- "):
            content = lines[i][1][2:].strip()
            item_indent = indent + 2
            if ":" in content and not content.startswith(("[", "\"", "'")):
                key, _, rest = content.partition(":")
                item = {}
                i += 1
                if rest.strip():
                    item[key.strip()] = _scalar(rest)
                elif i < len(lines) and lines[i][0] > item_indent:
                    item[key.strip()], i = parse_block(i, lines[i][0])
                if i < len(lines) and lines[i][0] == item_indent:
                    item, i = parse_map(i, item_indent, item)
                result.append(item)
            else:
                result.append(_scalar(content))
                i += 1
        return result, i

    data, _ = parse_map(0, 0) if lines else ({}, 0)
    return data


def load_yaml(path: Path):
    text = path.read_text(encoding="utf-8")
    return yaml.safe_load(text) if yaml else load_yaml_subset(text)


# ---------------------------------------------------------------- checks
def parse_time(value: str) -> datetime:
    dt = datetime.fromisoformat(str(value))
    if dt.tzinfo is None:
        raise ValueError("missing UTC offset")
    return dt


CUTOFF_RE = re.compile(r"(\d{4}) 年 (\d{1,2}) 月 (\d{1,2}) 日 (\d{1,2}):(\d{2})")
AMOUNT_WAN_RE = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*万")
AMOUNT_YUAN_RE = re.compile(r"¥\s?(\d{1,3}(?:,\d{3})+)")


def table_value(text: str, field: str) -> str | None:
    m = re.search(rf"^\|\s*{field}\s*\|\s*(.+?)\s*\|\s*$", text, re.M)
    return m.group(1) if m else None


def check(case_dir: Path, scenario_dir: Path) -> int:
    errors: list[str] = []
    warnings: list[str] = []
    case = load_yaml(case_dir / "case.yaml")
    case_id = case["id"]
    roles = {r["id"] for r in case.get("roles", [])}
    sources = {}
    for src in case.get("sources", []):
        sid = src["id"]
        if sid in sources:
            errors.append(f"{sid}: duplicate source ID")
        sources[sid] = src
        try:
            src["_time"] = parse_time(src["recorded_at"])
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{sid}: bad recorded_at {src.get('recorded_at')!r} ({exc})")
        for role in src.get("visible_to", []):
            if role not in roles:
                errors.append(f"{sid}: unknown role in visible_to: {role}")
        path = case_dir / src["path"]
        if not path.exists():
            errors.append(f"{sid}: missing file {src['path']}")
            continue
        first = path.read_text(encoding="utf-8").lstrip().splitlines()[0]
        if not first.startswith(f"# {sid} "):
            errors.append(f"{sid}: first line should start with '# {sid} ·', got {first[:40]!r}")

    # amounts
    ledger_path = case_dir / "reviewer" / "fact-ledger.yaml"
    if ledger_path.exists():
        ledger = load_yaml(ledger_path)
        numbers = ledger.get("canonical_numbers", {}) or {}
        allowed = {float(v) for k, v in numbers.items() if k != "allowed_extra"}
        allowed |= {float(v) for v in numbers.get("allowed_extra", []) or []}
        for sid, src in sources.items():
            path = case_dir / src["path"]
            if not path.exists():
                continue
            text = path.read_text(encoding="utf-8")
            found = [float(m) for m in AMOUNT_WAN_RE.findall(text)]
            found += [int(m.replace(",", "")) / 10000 for m in AMOUNT_YUAN_RE.findall(text)]
            for value in found:
                if value not in allowed:
                    warnings.append(f"{sid}: amount {value:g} 万 not in ledger canonical_numbers")

    # scenarios
    for sc in sorted(scenario_dir.glob("*.md")):
        text = sc.read_text(encoding="utf-8")
        if f"cases/{case_id}/" not in text:
            continue
        caller_cell = table_value(text, "调用者") or ""
        caller = re.search(r"`([\w-]+)`", caller_cell)
        cutoff_cell = table_value(text, "资料截止") or ""
        cm = CUTOFF_RE.search(cutoff_cell)
        visible_cell = table_value(text, "可见资料及顺序") or ""
        visible = re.findall(r"`([A-Z]+-\d+)`", visible_cell)
        if not (caller and cm and visible):
            errors.append(f"{sc.name}: could not read caller, cutoff or visible sources")
            continue
        tz = next(iter(sources.values()))["_time"].tzinfo
        cutoff = datetime(*map(int, cm.groups()), tzinfo=tz)
        seen_times = []
        for sid in visible:
            src = sources.get(sid)
            if not src:
                errors.append(f"{sc.name}: unknown source {sid}")
                continue
            if src["_time"] > cutoff:
                errors.append(f"{sc.name}: {sid} recorded after cutoff")
            if caller.group(1) not in src.get("visible_to", []):
                errors.append(f"{sc.name}: {sid} not visible to caller {caller.group(1)}")
            seen_times.append((src["_time"], sid))
        if len(set(visible)) != len(visible):
            errors.append(f"{sc.name}: duplicate source in visible list")
        if seen_times != sorted(seen_times):
            warnings.append(f"{sc.name}: visible sources are not in chronological order")
        missing = [s for s, v in sources.items()
                   if v["_time"] <= cutoff and caller.group(1) in v.get("visible_to", []) and s not in visible]
        if missing:
            warnings.append(f"{sc.name}: sources visible to caller before cutoff but not listed: {', '.join(missing)}")

    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    print(f"{case_id}: {len(sources)} sources, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("--scenarios", type=Path, default=None)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    scenario_dir = args.scenarios or root / "evals" / "scenarios"
    return check(args.case_dir, scenario_dir)


if __name__ == "__main__":
    sys.exit(main())
