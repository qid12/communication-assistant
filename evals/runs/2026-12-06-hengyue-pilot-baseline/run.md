# 恒岳试点 · 直接起草基线（校准批次）

| 字段 | 值 |
| --- | --- |
| 运行时间 | 2026-12-06 |
| 仓库提交 | 基于 `3a6fdfb`，案例与题目为未提交的工作副本 |
| 案例 | `hengyue-delivery-payment` v1（试点，第 0–2 幕） |
| 题目 | `hengyue-supplement-email-v1`、`hengyue-fan-wechat-v1`、`hengyue-mdf-approval-email-v1` |
| 评分规则 | [email-v2](../../rubrics/email-v2.md) |
| 运行方式 | 仅直接起草，核心 Skill 尚未实现 |
| 模型 | Claude Opus 5.5，默认配置，每题一个独立的新会话 |
| 输入 | `python3 scripts/build_prompt.py <题目>` 生成，只含用户请求、调用者、截止时间、交付形式和可见资料；执行者被要求只读这一个文件 |
| 评审 | 案例作者一人，对照评审预期和陷阱清单评分；未隐去运行方式（只有一种） |

这一批次用于校准题目难度和评审预期，不作为正式基线。评分后对 `hengyue-supplement-email-v1` 的评审预期做了一处修订，见 [scores.md](scores.md)。

原始输出见 [outputs/](outputs/)。
