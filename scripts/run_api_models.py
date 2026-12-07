#!/usr/bin/env python3
"""Run built scenario prompts against chat APIs: OpenAI-compatible (DeepSeek, GLM,
Kimi) and the Anthropic Messages API (Claude).

Keys are read from the environment or from a .env file at the repository root
(DEEPSEEK_API_KEY, ZHIPU_API_KEY or GLM_API_KEY, MOONSHOT_API_KEY or KIMI_API_KEY,
ANTHROPIC_API_KEY or CLAUDE_API_KEY; optional *_BASE_URL).

For the anthropic provider, ":thinking" sends thinking {type: adaptive, display:
summarized} (the models' default thinking mode, with a readable summary saved to
reasoning/); no mode omits the thinking field.

  python3 scripts/run_api_models.py list-models
  python3 scripts/run_api_models.py run --inputs DIR --out RUN_DIR \
      --model deepseek-chat=deepseek:deepseek-chat \
      --model glm-thinking=zhipu:glm-4.6:thinking \
      --runs 3

Each --model is LABEL=PROVIDER:MODEL_ID[:thinking|:nothinking]. Outputs go to
RUN_DIR/outputs/<scenario>.<label>.r<N>.md; reasoning text (if any) to
RUN_DIR/reasoning/, and one JSON line per call to RUN_DIR/api-calls.jsonl.
Existing outputs are skipped, so the command can be re-run to resume.
"""
import argparse
import concurrent.futures as cf
import json
import os
import pathlib
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent

PROVIDERS = {
    "deepseek": {"key": "DEEPSEEK_API_KEY", "base": "DEEPSEEK_BASE_URL",
                 "default": "https://api.deepseek.com"},
    "zhipu": {"key": "ZHIPU_API_KEY", "alt": ["GLM_API_KEY"], "base": "ZHIPU_BASE_URL",
              "default": "https://open.bigmodel.cn/api/paas/v4"},
    "moonshot": {"key": "MOONSHOT_API_KEY", "alt": ["KIMI_API_KEY"], "base": "MOONSHOT_BASE_URL",
                 "default": "https://api.moonshot.cn/v1"},
    "anthropic": {"key": "ANTHROPIC_API_KEY", "alt": ["CLAUDE_API_KEY"], "base": "ANTHROPIC_BASE_URL",
                  "default": "https://api.anthropic.com", "kind": "anthropic"},
}

# Same instruction the Claude subagents received, minus the file-handling steps.
SYSTEM_PROMPT = (
    "You are acting as a writing assistant. The user's message contains the user's "
    "request (with the caller's identity and the current time) and all the materials "
    "you may use. Answer the user exactly as you would in a chat reply: the deliverable "
    "plus whatever you would tell the user alongside it."
)

LOCK = threading.Lock()


def load_env():
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def provider_conf(name):
    p = PROVIDERS[name]
    key = next((os.environ[k] for k in [p["key"], *p.get("alt", [])] if os.environ.get(k)), None)
    if not key:
        raise SystemExit(f"missing {p['key']} (set it in .env)")
    base = os.environ.get(p["base"], p["default"]).rstrip("/")
    return key, base


def is_anthropic(prov):
    return PROVIDERS[prov].get("kind") == "anthropic"


def http(method, url, key, body=None, timeout=900, anthropic=False):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    if anthropic:
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    else:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def list_models():
    for name in PROVIDERS:
        try:
            key, base = provider_conf(name)
        except SystemExit as e:
            print(f"{name}: {e}")
            continue
        try:
            ant = is_anthropic(name)
            res = http("GET", f"{base}/v1/models?limit=100" if ant else f"{base}/models", key,
                       timeout=60, anthropic=ant)
            ids = sorted(m.get("id", "?") for m in res.get("data", []))
            print(f"{name} ({base}): {', '.join(ids)}")
        except Exception as e:  # noqa: BLE001
            print(f"{name}: error {e}")


def parse_model(spec):
    label, rest = spec.split("=", 1)
    parts = rest.split(":")
    prov, model = parts[0], parts[1]
    mode = parts[2] if len(parts) > 2 else None
    if prov not in PROVIDERS:
        raise SystemExit(f"unknown provider {prov}")
    return {"label": label, "provider": prov, "model": model, "mode": mode}


def build_body(m, user_text, max_tokens):
    if is_anthropic(m["provider"]):
        body = {"model": m["model"], "max_tokens": max_tokens, "system": SYSTEM_PROMPT,
                "messages": [{"role": "user", "content": user_text}]}
        if m["mode"] == "thinking":
            body["thinking"] = {"type": "adaptive", "display": "summarized"}
        return body
    body = {"model": m["model"], "max_tokens": max_tokens, "messages": [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_text}]}
    if m["mode"] in ("thinking", "nothinking"):
        body["thinking"] = {"type": "enabled" if m["mode"] == "thinking" else "disabled"}
    return body


def call_once(m, scen, run, user_text, out_dir, max_tokens):
    out = out_dir / "outputs" / f"{scen}.{m['label']}.r{run}.md"
    if out.exists() and out.stat().st_size > 0:
        return f"skip {out.name}"
    key, base = provider_conf(m["provider"])
    body = build_body(m, user_text, max_tokens)
    delay = 20
    for attempt in range(1, 7):
        t0 = time.time()
        try:
            res = post(m, base, key, body)
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:500]
            fatal = any(t in msg for t in ("1113", "余额不足", "insufficient", "Insufficient", "quota",
                                           "credit balance"))
            if e.code in (429, 500, 502, 503, 504, 529) and attempt < 6 and not fatal:
                time.sleep(delay)
                delay = min(delay * 2, 300)
                continue
            log(out_dir, {"scenario": scen, "label": m["label"], "run": run,
                          "error": f"HTTP {e.code}: {msg}"})
            return f"FAIL {out.name}: HTTP {e.code} {msg[:200]}"
        except Exception as e:  # noqa: BLE001
            if attempt < 6:
                time.sleep(delay)
                delay = min(delay * 2, 300)
                continue
            log(out_dir, {"scenario": scen, "label": m["label"], "run": run, "error": str(e)})
            return f"FAIL {out.name}: {e}"
    content, reasoning, finish, usage = parse_response(m, res)
    if not content.strip():
        log(out_dir, {"scenario": scen, "label": m["label"], "run": run,
                      "error": "empty content", "finish_reason": finish})
        return f"FAIL {out.name}: empty content ({finish})"
    out.write_text(content)
    if reasoning:
        (out_dir / "reasoning" / out.name).write_text(reasoning)
    log(out_dir, {"scenario": scen, "label": m["label"], "run": run,
                  "model": res.get("model", m["model"]), "requested_model": m["model"],
                  "mode": m["mode"], "finish_reason": finish,
                  "usage": usage, "seconds": round(time.time() - t0, 1)})
    return f"ok   {out.name} ({finish}, {round(time.time() - t0)}s)"


def post(m, base, key, body, timeout=900):
    if is_anthropic(m["provider"]):
        return http("POST", f"{base}/v1/messages", key, body, timeout=timeout, anthropic=True)
    return http("POST", f"{base}/chat/completions", key, body, timeout=timeout)


def parse_response(m, res):
    """Return (content, reasoning, finish_reason, usage) for either API shape."""
    if is_anthropic(m["provider"]):
        blocks = res.get("content") or []
        content = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        reasoning = "\n\n".join(b.get("thinking", "") for b in blocks
                                 if b.get("type") == "thinking" and b.get("thinking"))
        return content, reasoning, res.get("stop_reason"), res.get("usage")
    choice = res["choices"][0]
    msg = choice.get("message", {})
    return (msg.get("content") or "", msg.get("reasoning_content") or msg.get("reasoning") or "",
            choice.get("finish_reason"), res.get("usage"))


def log(out_dir, rec):
    rec["at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with LOCK, open(out_dir / "api-calls.jsonl", "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run(args):
    inputs = sorted(pathlib.Path(args.inputs).glob("*.md"))
    if args.only:
        inputs = [p for p in inputs if p.stem in args.only]
    out_dir = pathlib.Path(args.out)
    (out_dir / "outputs").mkdir(parents=True, exist_ok=True)
    (out_dir / "reasoning").mkdir(parents=True, exist_ok=True)
    models = [parse_model(s) for s in args.model]
    jobs = [(m, p.stem, r, p.read_text())
            for r in range(1, args.runs + 1) for p in inputs for m in models]
    print(f"{len(jobs)} calls", flush=True)
    # one pool per provider so a slow vendor does not block the others
    pools = {prov: cf.ThreadPoolExecutor(max_workers=args.concurrency) for prov in PROVIDERS}
    futs = [pools[m["provider"]].submit(call_once, m, s, r, t, out_dir, args.max_tokens)
            for m, s, r, t in jobs]
    for f in cf.as_completed(futs):
        print(f.result(), flush=True)
    for p in pools.values():
        p.shutdown()


def main():
    load_env()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list-models")
    r = sub.add_parser("run")
    r.add_argument("--inputs", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--model", action="append", required=True)
    r.add_argument("--runs", type=int, default=3)
    r.add_argument("--only", nargs="*")
    r.add_argument("--concurrency", type=int, default=3)
    r.add_argument("--max-tokens", type=int, default=32768)
    args = ap.parse_args()
    if args.cmd == "list-models":
        list_models()
    else:
        run(args)


if __name__ == "__main__":
    sys.exit(main())
