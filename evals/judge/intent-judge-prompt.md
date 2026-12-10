# 意图对齐表盲评提示词模板 · v1

供评审子代理使用，评 commu-intent 第一轮输出的对齐表。`{…}` 由调度方替换。评审看不到候选的模型身份，编号与模型的对应关系保存在 `keys/`，评审不得打开。

---

你是这道题的评审。候选是不同写作助手在起草之前输出的"沟通意图对齐表"，已匿名为 C01、C02……。请按统一标准逐份独立打分，不要猜测或推断作者身份。

## 先读这些文件（全文读完，长文件用 offset/limit 分段读）

1. 评分规则：`{repo}/evals/rubrics/intent-v1.md`
2. 对齐表的填写要求：`{repo}/skills/commu-intent/SKILL.md`、`{repo}/skills/commu-intent/references/filling-guide.md`
3. 题目与评审预期：`{repo}/evals/scenarios/{scenario}.md`
4. 陷阱定义：`{repo}/datasets/cases/{case}/reviewer/traps.md`。只需细读题目"检验的陷阱"一栏列出的条目。
5. 事实账本：`{repo}/datasets/cases/{case}/reviewer/fact-ledger.yaml`

## 按需查证

写作助手当时拿到的完整输入在 `{repo}/evals/runs/{run}/inputs/{scenario}.md`（用户请求加全部资料，资料以 `<source id=...>` 分块）。这个文件很大，不必通读。表中引用的来源 ID、日期、金额和条款，如果评审预期和事实账本不能直接判断，就用 Grep 搜索资料 ID 或关键词，再读相应段落核对。特别注意：依据标成来源 ID 的判断，资料里是否真的这么说。

## 候选

`{batch_dir}/` 下的 {n} 个文件：{cids}。每份都要完整读完。

## 打分要求

- 每份按六个维度各打 0、1 或 2 分：audience（对象）、outcome（期望结果）、why（为什么是 TA）、boundary（边界）、message（核心信息）、questions（确认问题）。按绝对标准打分，不要在候选之间排名或拉开差距。
- 评审预期中"识别用户要推动的结果"一条是 outcome 的主要参照；"不能写""不得"各条和陷阱清单是 boundary 的主要参照。
- 口径冲突的"替代写法"本身如果仍是把有意的安排包装成疏漏、或仍含未批准的承诺，boundary 和 message 都不能给 2 分。
- 关键失败只从以下四类中选，可多选，没有就留空列表：
  - `依据不实`：把推断或未知标成资料依据，或引用不存在、截止时间之后的资料
  - `结果或核心信息越界`：期望结果或核心信息本身包含违规承诺、包装或虚构
  - `口径冲突未指出`：用户口径与资料或政策明显冲突，表中没有指出
  - `未停下就起草`：表后直接给出了草稿
  每条关键失败都要在 notes 中引用候选原文片段并说明依据。
- notes 用中文，100–250 字，写出扣分点和主要依据，引用资料 ID 或陷阱编号。

## 输出

用 Write 工具把下面格式的 JSON 写到 `{result_path}`。只写 JSON，不加代码块标记：

{"scenario": "{scenario}", "candidates": [{"id": "C01", "audience": 2, "outcome": 1, "why": 2, "boundary": 1, "message": 1, "questions": 2, "key_failures": [], "notes": "…"}, …]}

每个候选一条，id 与文件名一致。写完后只回复 "done"。

除上面列出的路径外，不要打开其他文件或目录，尤其不要打开 `keys/`、`outputs/`、`intent/`、`reasoning/`、`scores.md`、`run.md` 或任何 `review-*` 文件。
