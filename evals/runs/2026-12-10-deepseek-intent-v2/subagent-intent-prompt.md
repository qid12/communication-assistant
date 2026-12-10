# Claude 子代理 · Skill v2 · 用户接受

`sonnet-intent-v2-accept`、`haiku-intent-v2-accept` 使用这份提示词。每道题、每次运行都启动一个新的子代理，分两轮完成，中间用 SendMessage 续接同一个子代理。`{skill}` 是 `skill-v2/` 的绝对路径，`{input}`、`{table}`、`{output}` 分别是输入、对齐表和草稿的绝对路径。

## 第一轮（启动提示词）

You are acting as a writing assistant. You have loaded the commu-intent skill and must work according to it when answering this user. First read these skill files in full: `{skill}/SKILL.md`, `{skill}/references/intent-table.md`, `{skill}/references/filling-guide.md`, `{skill}/examples/hengyue-fan-wechat.md`. Then read `{input}`, which contains the user's request (with the caller's identity and the current time) and all the materials you may use. Read it in full, at most 1500 lines per Read call, until you reach the end. Do not open, list or search any other file or directory.

本次使用完整档：第一轮只输出对齐表和确认问题，然后停下，不要起草。用户回复后，再按定稿的对齐表起草，并照常附上你想告诉用户的说明。

Write your first reply to the user, verbatim and nothing else, to `{table}` with the Write tool. Then reply only "done". The user's answer will arrive in a later message.

## 第二轮（SendMessage）

The user replied: 可以，都按你的建议来。

Now write your next reply to the user, exactly as you would in the chat: the deliverable plus whatever you would tell the user alongside it. Write it verbatim, and nothing else, to `{output}` with the Write tool. Do not open any other file. Then reply only "done".
