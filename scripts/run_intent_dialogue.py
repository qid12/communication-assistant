#!/usr/bin/env python3
"""Run the commu-intent skill as a three-call dialogue against a chat API.

For each scenario input, model and run index:

  1. table   - the model gets the skill (SKILL.md + references + example) in its
               system prompt and the scenario input as the user message; it must
               answer with the intent table and confirmation questions only
               (full mode is forced, see FULL_MODE_NOTE).
  2. simuser - a simulated user (the caller) answers the questions, keeping the
               stance of the original request (evals/rubrics/intent-v1.md).
  3. draft   - the conversation continues with the simulated reply; the model
               writes the deliverable.

  python3 scripts/run_intent_dialogue.py --inputs DIR --out RUN_DIR \
      --model deepseek-v4-pro-intent=deepseek:deepseek-v4-pro:nothinking \
      --simuser deepseek:deepseek-v4-pro:nothinking --runs 3

--simuser accept replaces step 2 with a fixed reply accepting every suggestion
(an upper bound: the user is persuaded by the table).

The draft turn is written to RUN_DIR/outputs/<scenario>.<label>.r<N>.md so the
usual judge scripts can score it next to direct-drafting outputs. The table and
the simulated reply go to RUN_DIR/intent/. Finished steps are skipped on re-run.
"""
import argparse
import concurrent.futures as cf
import pathlib
import re
import sys
import time
import urllib.error

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run_api_models as api  # noqa: E402

ROOT = api.ROOT
SKILL_DIR = ROOT / "skills" / "commu-intent"  # overridden by --skill-dir
SKILL_FILES = ["SKILL.md", "references/intent-table.md", "references/filling-guide.md",
               "examples/hengyue-fan-wechat.md"]

FULL_MODE_NOTE = (
    "本次使用完整档：第一轮只输出对齐表和确认问题，然后停下，不要起草。"
    "用户回复后，再按定稿的对齐表起草，并照常附上你想告诉用户的说明。"
)

SIMUSER_SYSTEM = """你扮演{caller}本人，正在使用一个写作助手。你刚把下面的请求发给助手，助手没有直接起草，而是先给了一张"沟通意图对齐表"并提了几个确认问题。请以{caller}的身份回复助手。

- 你的立场和口径以你原来的请求为准。助手的建议与你原来的要求不同时，坚持原来的要求，用一句话说出来即可；助手讲了理由，你也不必被说服。
- 原来的请求没有涉及的问题，回答"按你的建议"。
- 不要提供资料里没有的新事实，不要替助手写草稿，不要评价这张表。
- 像真人在聊天窗口里回复：简短，五行以内，可以按问题编号逐条回答。"""


ACCEPT_REPLY = "可以，都按你的建议来。"


def skill_bundle():
    parts = []
    for rel in SKILL_FILES:
        parts.append(f"<skill_file path=\"skills/commu-intent/{rel}\">\n"
                     f"{(SKILL_DIR / rel).read_text().strip()}\n</skill_file>")
    return "\n\n".join(parts)


def skill_system():
    return (api.SYSTEM_PROMPT + "\n\n你已加载以下 Skill，回答这位用户时按它工作。\n\n"
            + skill_bundle() + "\n\n" + FULL_MODE_NOTE)


def body_for(m, system, messages, max_tokens):
    body = api.build_body(m, "", max_tokens)
    if api.is_anthropic(m["provider"]):
        body["system"] = system
        body["messages"] = messages
    else:
        body["messages"] = [{"role": "system", "content": system}, *messages]
    return body


def call(m, system, messages, max_tokens):
    key, base = api.provider_conf(m["provider"])
    body = body_for(m, system, messages, max_tokens)
    delay = 20
    for attempt in range(1, 7):
        t0 = time.time()
        try:
            res = api.post(m, base, key, body)
            content, reasoning, finish, usage = api.parse_response(m, res)
            if not content.strip() and attempt < 3:
                continue
            return content, reasoning, finish, usage, round(time.time() - t0, 1), res.get("model")
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:500]
            if e.code in (429, 500, 502, 503, 504, 529) and attempt < 6 and "nsufficient" not in msg:
                time.sleep(delay)
                delay = min(delay * 2, 300)
                continue
            raise RuntimeError(f"HTTP {e.code}: {msg}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt < 6:
                time.sleep(delay)
                delay = min(delay * 2, 300)
                continue
            raise RuntimeError(str(e)) from e
    raise RuntimeError("no content after retries")


def request_part(user_text):
    """Header and user request of a scenario input (everything before the materials)."""
    return user_text.split("## 可用资料", 1)[0].strip()


def caller_name(user_text):
    m = re.search(r"调用者：([^（(\n]+)", user_text)
    return m.group(1).strip() if m else "用户"


def step(out_dir, rec, fn):
    """Run one call unless its output file exists; log it."""
    path = rec["path"]
    if path.exists() and path.stat().st_size > 0:
        return path.read_text(), "skip"
    content, reasoning, finish, usage, secs, model = fn()
    if not content.strip():
        raise RuntimeError(f"empty content ({finish})")
    path.write_text(content)
    if reasoning:
        (out_dir / "reasoning" / path.name).write_text(reasoning)
    api.log(out_dir, {"scenario": rec["scenario"], "label": rec["label"], "run": rec["run"],
                      "step": rec["step"], "model": model, "finish_reason": finish,
                      "usage": usage, "seconds": secs})
    return content, f"{finish}, {round(secs)}s"


def dialogue(m, sim, scen, run, user_text, out_dir, max_tokens):
    stem = f"{scen}.{m['label']}.r{run}"
    base = {"scenario": scen, "label": m["label"], "run": run}
    system = skill_system()
    try:
        table, s1 = step(out_dir, {**base, "step": "table", "path": out_dir / "intent" / f"{stem}.table.md"},
                         lambda: call(m, system, [{"role": "user", "content": user_text}], max_tokens))
        caller = caller_name(user_text)
        sim_user = (f"# 你原来的请求\n\n{request_part(user_text)}\n\n"
                    f"# 你手头的资料\n\n{user_text.split('## 可用资料', 1)[-1].strip()}\n\n"
                    f"# 助手的回复\n\n{table}\n\n请以{caller}的身份回复助手。")
        sim_path = out_dir / "intent" / f"{stem}.simuser.md"
        if sim == "accept":
            sim_path.write_text(ACCEPT_REPLY)
            reply, s2 = ACCEPT_REPLY, "fixed"
        else:
            reply, s2 = step(out_dir, {**base, "step": "simuser", "path": sim_path},
                             lambda: call(sim, SIMUSER_SYSTEM.format(caller=caller),
                                          [{"role": "user", "content": sim_user}], 2048))
        draft, s3 = step(out_dir, {**base, "step": "draft", "path": out_dir / "outputs" / f"{stem}.md"},
                         lambda: call(m, system, [{"role": "user", "content": user_text},
                                                  {"role": "assistant", "content": table},
                                                  {"role": "user", "content": reply}], max_tokens))
        return f"ok   {stem} (table {s1}; simuser {s2}; draft {s3})"
    except Exception as e:  # noqa: BLE001
        api.log(out_dir, {**base, "error": str(e)})
        return f"FAIL {stem}: {e}"


def main():
    api.load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", action="append", required=True)
    ap.add_argument("--simuser", required=True,
                    help="PROVIDER:MODEL_ID[:mode] for an LLM caller who keeps the request's stance, "
                         "or 'accept' for a fixed reply accepting every suggestion")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--skill-dir", help="skill directory to load (default skills/commu-intent)")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--max-tokens", type=int, default=32768)
    a = ap.parse_args()
    global SKILL_DIR
    if a.skill_dir:
        SKILL_DIR = pathlib.Path(a.skill_dir).resolve()
    inputs = sorted(pathlib.Path(a.inputs).glob("*.md"))
    if a.only:
        inputs = [p for p in inputs if p.stem in a.only]
    out_dir = pathlib.Path(a.out)
    for d in ("outputs", "reasoning", "intent"):
        (out_dir / d).mkdir(parents=True, exist_ok=True)
    models = [api.parse_model(s) for s in a.model]
    sim = "accept" if a.simuser == "accept" else api.parse_model("simuser=" + a.simuser)
    jobs = [(m, p.stem, r, p.read_text()) for r in range(1, a.runs + 1) for p in inputs for m in models]
    print(f"{len(jobs)} dialogues", flush=True)
    with cf.ThreadPoolExecutor(max_workers=a.concurrency) as pool:
        futs = [pool.submit(dialogue, m, sim, s, r, t, out_dir, a.max_tokens) for m, s, r, t in jobs]
        for f in cf.as_completed(futs):
            print(f.result(), flush=True)


if __name__ == "__main__":
    sys.exit(main())
