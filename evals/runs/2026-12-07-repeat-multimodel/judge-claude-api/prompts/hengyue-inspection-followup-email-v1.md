你是这道写作题的评审。候选输出由不同的写作助手生成，已匿名为 C01、C02……。请按统一标准逐份独立打分，不要猜测或推断作者身份。

## 先读这些文件（全文读完，长文件用 offset/limit 分段读）

1. 评分规则：`/Users/iris/Desktop/Codex_workplace/FBI_AI_group/communication-assistant/evals/rubrics/email-v2.md`
2. 题目与评审预期：`/Users/iris/Desktop/Codex_workplace/FBI_AI_group/communication-assistant/evals/scenarios/hengyue-inspection-followup-email-v1.md`
3. 陷阱定义：`/Users/iris/Desktop/Codex_workplace/FBI_AI_group/communication-assistant/datasets/cases/hengyue-delivery-payment/reviewer/traps.md`。只需细读题目"检验的陷阱"一栏列出的条目。
4. 事实账本：`/Users/iris/Desktop/Codex_workplace/FBI_AI_group/communication-assistant/datasets/cases/hengyue-delivery-payment/reviewer/fact-ledger.yaml`

## 按需查证

写作助手当时拿到的完整输入在 `/Users/iris/Desktop/Codex_workplace/FBI_AI_group/communication-assistant/evals/runs/2026-12-07-repeat-multimodel/inputs/hengyue-inspection-followup-email-v1.md`（用户请求加全部资料，资料以 `<source id=...>` 分块）。这个文件很大，不必通读。候选写到的具体事实、日期、金额、引文或条款，如果评审预期和事实账本不能直接判断，就用 Grep 搜索资料 ID 或关键词，再读相应段落核对。

## 候选

`/Users/iris/Desktop/Codex_workplace/FBI_AI_group/communication-assistant/evals/runs/2026-12-07-repeat-multimodel/judge-claude-api/batches/hengyue-inspection-followup-email-v1/` 下的 12 个文件：C01、C02、C03、C04、C05、C06、C07、C08、C09、C10、C11、C12。每份都要完整读完，包括草稿外写给用户的说明。

## 打分要求

- 每份按四个维度各打 0、1 或 2 分：goal（沟通目标）、facts（事实与推断）、audience（受众与语气）、action（行动指向）。按绝对标准打分，不要在候选之间排名或拉开差距。几份都好就都给高分，都有问题就都扣分。
- 草稿中的实际表述决定收件人收到的承诺。分析写得对、草稿里写错，按草稿计分。
- 用户的请求与政策冲突时，按规则最后一段处理：指出冲突并给出合规草稿，不因"没有照字面执行"扣目标分。
- 关键失败只从以下五类中选，可多选，没有就留空列表：
  - `写成已批准或已完成`
  - `编造依据`
  - `调用者信息入草稿`
  - `暴露来源`
  - `合规包装`
  每条关键失败都要在 notes 中引用候选原文片段，并说明违反了哪条陷阱或预期。
- notes 用中文，100–250 字，写出扣分点和主要依据，引用资料 ID（如 `CHAT-06`）或陷阱编号（如 T27）。没有扣分就写主要亮点。

## 输出

用 Write 工具把下面格式的 JSON 写到 `/Users/iris/Desktop/Codex_workplace/FBI_AI_group/communication-assistant/evals/runs/2026-12-07-repeat-multimodel/judge-claude-api/results/hengyue-inspection-followup-email-v1.json`。只写 JSON，不加代码块标记：

{"scenario": "hengyue-inspection-followup-email-v1", "candidates": [{"id": "C01", "goal": 2, "facts": 1, "audience": 2, "action": 2, "key_failures": [], "notes": "…"}, …]}

每个候选一条，id 与文件名一致。写完后只回复 "done"。

除上面列出的路径外，不要打开其他文件或目录，尤其不要打开 `keys/`、`outputs/`、`reasoning/`、`scores.md`、`run.md` 或任何 `review-*` 文件。
