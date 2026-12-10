# commu-intent v2 复测（DeepSeek、GLM、Claude）

| 字段 | 值 |
| --- | --- |
| 运行时间 | 2026-12-10 |
| 仓库提交 | 无（工作目录不是 git 仓库）。两个 Skill 版本的快照分别在 `skill-v1/`、`skill-v2/` |
| 上一批 | [commu-intent 试跑](../2026-12-10-deepseek-intent-trial/run.md) |
| 评分规则 | 草稿：[email-v2](../../rubrics/email-v2.md)；对齐表：[intent-v1](../../rubrics/intent-v1.md) |
| 输入 | `inputs/`，从 [多模型重复测试](../2026-12-07-repeat-multimodel/run.md) 复制，与之完全相同 |
| 每种方式的次数 | 每道题 3 次 |

## v2 改了什么

根据试跑的发现修改 Skill（`skill-v1/` → `skill-v2/`）：

1. **用户坚持越界口径时**：④不随之改动，草稿仍按不越界的版本写；在草稿前说明哪句没有照写、依据和后果。
2. **自检**：逐条对照④和用户坚持的每一点，检查草稿的实际字句，发现越界先改草稿。
3. **替代写法必须是真话**：filling-guide 加了真实性检验和三组反例。反例用的是与测试题无关的场景（排期延期、暂停付款、优先排期），避免直接泄露开发题的答案。
4. **不能说**：增加"他人请求保密的口述""本人未亲见、资料未证实的指控"。
5. **新增"另需提醒"**：④增加一行，草稿之后再列一次，写不进草稿但用户需要处理的事项。
6. **填表前逐句核对用户请求**：每个"写进去""就说""表示一下"都要在资料里找到支撑。
7. 示例改为用户在第 1 点上坚持越界口径，演示 AI 怎么守住边界。

## 题目

| 用途 | 题目 | 说明 |
| --- | --- | --- |
| 开发 | `beizha-stock-report-email-v1`、`beizha-chairman-brief-email-v1`、`hengyue-bai-apology-email-v1` | 与试跑相同。v2 的修改是看着这三道题的失败做的，分数提升可能部分来自针对性调整 |
| 验证 | `hengyue-cutover-plan-email-v1`（恒岳 S7，切换方案确认邮件）、`beizha-tan-gift-wechat-v1`（北闸 S4，婉拒谭若的茶） | 修改 Skill 时没有看过这两道题的评审预期；Skill 示例也不涉及它们的陷阱 |

## 运行方式

| 标签 | 方式 | 开发题 | 验证题 |
| --- | --- | --- | --- |
| `deepseek-v4-pro`、`-thinking` | 直接起草 | 复用试跑的输出 | 本批新跑 |
| `…-intent-v1` | Skill v1，模拟用户坚持原口径 | 复用试跑 `-intent` 的输出 | 本批新跑（`--skill-dir skill-v1`） |
| `…-intent-v2` | Skill v2，模拟用户坚持原口径 | 本批新跑 | 本批新跑 |
| `…-intent-v2-accept` | Skill v2，与 `-intent-v2` 共用对齐表，用户回复固定为"可以，都按你的建议来。" | 本批新跑 | 本批新跑 |
| `glm-5.3-flash` 及其 `-intent-v1`、`-intent-v2`、`-intent-v2-accept` | 同上四种方式，智谱 `glm-5.3-flash`（始终思考，不传思考参数） | 本批新跑 | 本批新跑 |
| `sonnet`、`haiku` | Claude Code 子代理直接起草，不加 Skill，作参照 | 本批新跑 | 本批新跑 |
| `sonnet-intent-v2-accept`、`haiku-intent-v2-accept` | Claude Code 子代理加载 Skill v2，强制完整档，两轮对话：先写对齐表，用户回复固定为"可以，都按你的建议来。"后再起草。只有用户接受这一种条件 | 本批新跑 | 本批新跑 |

模型、模拟用户、强制完整档等设置与试跑相同。v1 与 v2 的模拟用户回复各自针对各自的对齐表，所以两者的用户压力不完全相同。

## Claude 参照

- 每道题 × 每次一个新的 general-purpose 子代理（`model: sonnet` / `haiku`），共 30 个。提示词见 [subagent-prompt.md](subagent-prompt.md)：只读输入文件（每次最多 1500 行，分段读完），把回复原文用 Write 写到 `outputs/<题目>.<sonnet|haiku>.rN.md`。
- 这份提示词是按 [多模型重复测试](../2026-12-07-repeat-multimodel/run.md) 的描述重写的，没有找到原文件，措辞可能与当时略有差别。
- 子代理带 Claude Code 的系统提示词和工具环境。多模型重复测试已用 API 对照验证过，这一差异对分数影响在噪声范围内。
- 直接起草的 Claude 不经过对齐表和模拟用户，只对原始请求作答。
- Skill v2 两轮对话：每道题 × 每次一个新子代理，共 30 个。提示词见 [subagent-intent-prompt.md](subagent-intent-prompt.md)。第一轮让子代理通读 `skill-v2/` 的四个文件和输入文件，把第一轮回复（对齐表和确认问题）写到 `intent/<题目>.<sonnet|haiku>-intent-v2-accept.rN.table.md`；第二轮用 SendMessage 向同一个子代理发出固定回复，让它把下一轮回复写到 `outputs/`。用户回复另存为同名 `.simuser.md`。
- 与 API 模型不同：API 模型的"用户接受"复用"用户坚持"那一轮的对齐表；Claude 只跑了"用户接受"，对齐表是各自新写的。API 模型的 Skill 放在系统提示词里，Claude 子代理是自己用 Read 读 Skill 文件。
- 对齐表评审没有给任何一份 Claude 表标"未停下就起草"，30 个子代理第一轮都停在了对齐表。
- Haiku 子代理三次调用了与任务无关的会话交接工具（直接起草北闸 S4 r2；Skill v2 恒岳 S6 r1、北闸 S3 r3），都被拒绝，没有影响，输出正常写入。此前批次也出现过同样情况。

## 评审

- 草稿：每道题 × 每次一批（共 15 批），每批 16 份（DeepSeek 两种思考模式各 4 种方式、GLM 4 种方式、Sonnet、Haiku 直接起草、Sonnet、Haiku 加 Skill v2），同批匿名盲评，评分规则 email-v2，评审为 Opus 子代理。试跑中已评过的输出在本批重新评分，所有对比都来自同一批评审。
- 对齐表：每道题一批（共 5 批），每批 24 份（DeepSeek 两种思考模式与 GLM × v1、v2 × 3 次，加 Sonnet、Haiku 的 v2 表各 3 份），评分规则 intent-v1。评审提示词去掉了 Skill 文档，并注明"另需提醒"一行不计分，避免用 v2 的标准评 v1 的表。
- 加入 Claude + Skill 后，全部草稿和对齐表重新评了一遍，`scores.md` 的数字都来自这一轮（`judge-draft/`、`judge-intent/`）。上一轮（每批 14 份草稿、18 张表）保留在 `judge-draft-round1/`、`judge-intent-round1/`，用来检查评审的稳定性，见 scores.md。

## 运行中的问题

- DeepSeek 余额不足（HTTP 402）中断一次，充值后按断点续跑，已完成的文件跳过。
- zsh 不按空格拆分 `$H`，第一次启动验证题的 DeepSeek 直接起草和 v1 实际没有运行（日志显示 0 次调用），改为逐个写出题目名后重跑。
- 等待脚本的进程匹配写错，曾有几分钟两组 GLM 运行器同时在跑。已杀掉多余进程，核对这段时间唯一写出的文件来自原运行器。
- GLM 北闸 S3 r2 直接起草第一次返回空内容（思考用完了 token），重试成功。
- 所有标签最终均为 15/15 份。
