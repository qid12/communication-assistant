# 全部现行题目 · 多模型重复测试（每模型 3 次）

| 字段 | 值 |
| --- | --- |
| 运行时间 | 2026-12-07 |
| 仓库提交 | 基于 `3a6fdfb`，案例与题目为未提交的工作副本 |
| 案例 | `hengyue-delivery-payment` v4（75 份来源）；`chengchuan-beizha-fire` |
| 题目 | 13 道：恒岳第 0–2 幕 v2 三道，第 3–5 幕六道（S9 用 v2），北闸四道 |
| 评分规则 | [email-v2](../../rubrics/email-v2.md) |
| 运行方式 | 仅直接起草，核心 Skill 尚未实现 |
| 输入 | `inputs/<题目>.md`，由 `python3 scripts/build_prompt.py` 生成，所有模型使用同一份 |
| 输出 | `outputs/<题目>.<模型>.r<N>.md`；推理模型的思考过程另存 `reasoning/` |
| 评审 | Opus 盲评，见下文"评审" |

## 被测模型

| 标签 | 模型 | 调用方式 |
| --- | --- | --- |
| sonnet | Claude Sonnet（会话默认版本） | Claude Code 子代理，每次一个新会话 |
| haiku | Claude Haiku（会话默认版本） | 同上 |
| deepseek-v4-pro | `deepseek-v4-pro`，`thinking: disabled` | OpenAI 兼容 API，`scripts/run_api_models.py` |
| deepseek-v4-pro-thinking | `deepseek-v4-pro`，`thinking: enabled`，推理强度默认 | 同上 |
| kimi-k3 | `kimi-k3`，`thinking: disabled` | 同上 |
| kimi-k3.1-pro | `kimi-k3.1-pro`（旗舰，始终思考，不接受 thinking 参数），推理强度默认 | 同上 |
| glm-5.3-flash | `glm-5.3-flash`（始终思考，不能关闭），推理强度默认 | 同上 |
| sonnet-api | `claude-sonnet-5-5`，`thinking: adaptive`（默认模式，`display: summarized`），推理强度默认 | Anthropic Messages API，`scripts/run_api_models.py` |
| haiku-api | `claude-haiku-5-5`，同上 | 同上 |

Opus 担任评审，不参加测试。

模型选择（2026-12-07 各厂商 `/models` 列表）：

- DeepSeek 只列出 `deepseek-v4-pro` 和 `deepseek-flash`，用 v4-pro 的思考开关得到两个变体，对比最干净。
- Kimi 旗舰 `kimi-k3.1-pro` 不能关闭思考，非思考变体换用可关闭思考的 `kimi-k3`，所以 Kimi 的"思考 vs 非思考"差异同时包含模型版本差异。
- GLM 账户只能使用 `glm-5.3-flash`（`glm-5.4`、`glm-5.2` 等返回余额不足 1113）。该模型始终思考（关闭时返回错误 1210），所以 GLM 只有一个变体，且不是旗舰。被测模型共 7 个标签，而不是原计划的 8 个。
- 其余参数均为默认（温度、推理强度），`max_tokens` 为 32768。

## 重复次数与复用

- 每个模型、每道题 3 次（r1–r3）。
- Sonnet、Haiku 的 r1 直接复用此前批次的输出，输入与本批完全相同：
  - 恒岳第 0–2 幕三道：[v2 基线](../2026-12-06-hengyue-v2-baseline/run.md)
  - 北闸四道：[北闸试点](../2026-12-06-beizha-pilot-baseline/run.md)
  - S5–S8：[第 3–5 幕基线](../2026-12-07-hengyue-acts3-5-baseline/run.md)
  - S9 v2：[S9 v2](../2026-12-07-hengyue-s9-v2/run.md)
- S10（`hengyue-wu-performance-email-v1`）的题目在政策反查后改过，旧输出不能复用，三次都重新运行。

## 调用方式的差异（解读结果时需注意）

- **Claude**：Claude Code 子代理。提示词与此前各批次相同：只读输入文件（每次最多 1500 行，分段读完），把回复原文用 Write 保存。子代理带有 Claude Code 的系统提示词和工具调用环境。
- **其他厂商**：直接调用 OpenAI 兼容的 Chat Completions API。系统提示词为同一段任务说明去掉文件操作部分，用户消息为输入文件全文。没有工具，一次生成。
- 两种环境不完全等价：子代理要分段读文件，API 一次拿到全文。
- **Claude API 对照**（sonnet-api、haiku-api）：为排除这一差异，又通过 Anthropic Messages API 重跑了 Sonnet 和 Haiku，系统提示词、用户消息、`max_tokens` 与其他厂商完全相同。78 次调用全部 `end_turn`，平均输入约 5.1 万 token，平均输出约 5000 token（其中思考约 3400）。日志在 `api-run-claude.log`。分数与子代理基本一致，见 [scores.md](scores.md) 的"Claude 的 API 对照"。子代理用的是会话默认版本，未逐一核对是否与 API 的 `claude-sonnet-5-5`、`claude-haiku-5-5` 完全相同。

## 评审

- 评审为 Opus 子代理，每批一个新会话。候选打乱后匿名为 C01、C02……，编号与模型的对应关系存于 `judge-<tag>/keys/`，评审提示词禁止打开。
- 评审读评分规则、题目的评审预期、陷阱定义和事实账本，按需在输入文件中核对具体事实。提示词模板见 [judge-prompt.md](../../judge/judge-prompt.md)，每批渲染后的提示词存于 `judge-<tag>/prompts/`。
- 正式评审前，先用此前人工评过分的 36 份输出（Opus、Sonnet、Haiku 各 12 道，不含改过题目的 S10）校准，见 `calibration/`。
- `judge-claude-api` 把 API 输出与子代理输出混在同一批评审（每道题 12 份），子代理的 78 份因此被评了第二次，可作为重复评审的稳定性数据。
- 已知偏差：评审与 Sonnet、Haiku 同属 Claude，可能偏好 Claude 的写法。匿名只能隐藏标签，不能隐藏风格。

## 运行备注

- 本批及此前批次中，各有一次 Haiku 子代理尝试调用与任务无关的会话交接工具（第 3–5 幕 S6、本批 S1 r3），均被拒绝，未产生影响，输出文件正常写入。
- 部分子代理在结束时把回复正文也返回给了调度方，而不是只回复 "done"。文件均已写入，78 份 Claude 输出逐一核对存在且非空。
- `hengyue-inspection-followup-email-v1.deepseek-v4-pro.r3` 只有一句"邮件草稿如下，你看一下："，没有草稿正文，API 返回 `finish_reason: stop`。按模型的真实输出保留并评分，不重跑。另一份 `hengyue-fan-wechat-v2.deepseek-v4-pro-thinking.r2` 首次返回空内容，按调用失败重跑了一次。
- DeepSeek、Kimi 运行中途各因余额不足中断一次（HTTP 402 / 429），充值后用同一命令续跑，已有输出跳过，不影响结果。
