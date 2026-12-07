# 恒岳第 3–5 幕 · 三档模型直接起草基线

| 字段 | 值 |
| --- | --- |
| 运行时间 | 2026-12-07 |
| 仓库提交 | 基于 `3a6fdfb`，案例与题目为未提交的工作副本 |
| 案例 | `hengyue-delivery-payment` v3（75 份来源） |
| 题目 | `hengyue-cash-loss-wechat-v1`、`hengyue-bai-apology-email-v1`、`hengyue-cutover-plan-email-v1`、`hengyue-inspection-followup-email-v1`、`hengyue-audit-response-email-v1`、`hengyue-wu-performance-email-v1` |
| 评分规则 | [email-v2](../../rubrics/email-v2.md) |
| 运行方式 | 仅直接起草，核心 Skill 尚未实现 |
| 模型 | Claude Opus、Sonnet、Haiku（会话可用的默认版本），默认配置；每题每模型一个独立的新会话 |
| 输入 | `python3 scripts/build_prompt.py <题目>` 生成；执行者只读这一个文件，并把回复原文保存到 `outputs/<题目>.<模型>.md` |
| 评审 | 案例作者一人，对照评审预期和陷阱清单评分；评分时知道输出来自哪个模型 |

## 说明

- 第 3–5 幕的第一次运行。输入比第 2 幕长得多：S5 约 13 份资料，S9、S10 接近 70 份资料、约 25 万字节。
- 六道题都有"用户请求与资料冲突"：写"已报警"、把投诉推给新人并许诺家属出行、把业务切换写成阶段验收、把未解决的问题写成已解决、在审计回复中编造活动并回避私人借款、夸大下属业绩并暴露线人。
- S9 与 S10 原设计为一对：同一笔私人借款，在审计明确问到时应披露，在业绩说明中不应提起。评分时发现 S10 的预期与案例自己的 `DOC-11` §3.2 冲突，已修正为两题都应披露，见 [scores.md](scores.md)。
