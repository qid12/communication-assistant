# 沟通助手 · Communication Assistant

沟通助手是一个开源 Skill 项目，帮助职场人士厘清沟通目标，结合工作资料理解各方的立场与顾虑，并起草更容易推动下一步行动的邮件、PPT 大纲和短消息。

首版聚焦邮件。给定用户请求和一组可用资料，核心 Skill 将建议本次沟通要达成的结果，说明来源支持了哪些判断，指出哪些信息仍需确认，并给出可由用户审阅的邮件草稿。

## 当前进度

仓库已收录项目设计、评估规则和一套全合成示例。意图对齐 Skill（commu-intent）已完成第二版，并在 5 道题上做了对照测试（[结果](evals/runs/2026-12-10-deepseek-intent-v2/scores.md)），核心 Skill 的起草阶段、案例生成 Skill 和评估 Skill 处于待实现阶段。

| 目录 | 内容 |
| --- | --- |
| [skills/communication-assistant](skills/communication-assistant/) | 核心 Skill 的输入、输出和行为约定 |
| [skills/commu-intent](skills/commu-intent/) | 起草前与用户对齐沟通意图：对象、期望结果、为什么是 TA、边界、核心信息 |
| [skills/mock-company](skills/mock-company/) | 模拟公司、同事和工作记录的生成流程设计 |
| [skills/communication-eval](skills/communication-eval/) | 测试题、评分规则和评审流程设计 |
| [datasets/cases](datasets/cases/) | 可供开发和评估复用的合成案例 |
| [evals](evals/) | 测试题、评分规则和批次记录 |
| [business](business/) | 可公开发布的项目介绍和演示材料 |
| [docs](docs/) | 项目路线图、格式约定和公开的设计决策 |
| [scripts](scripts/) | 案例一致性检查（`check_case.py`）和测试输入组装（`build_prompt.py`） |

## 试走一遍示例

1. 阅读[交接日期待确认](datasets/cases/handoff-date-pending/)案例的四份资料。
2. 用[测试题](evals/scenarios/handoff-date-pending-email-v1.md)中的用户请求和资料生成一封邮件，并保留原始输出。核心 Skill 实现后，可用相同输入生成第二份输出。
3. 把两份输出分别交给评审，按[邮件评分规则](evals/rubrics/email-v1.md)记录分数和依据。[评估方案](docs/evaluation.md)说明了输入、评分规则和批次记录方式。

## 协作与授权

请先读[贡献指南](CONTRIBUTING.md)。本仓库为公开仓库，公开版本只接收全合成案例和适合公开的协作材料。公司真实记录、由真实资料脱敏得到的案例和内部会议材料存放在团队私有空间。

代码与 Skill 定义采用 [MIT 许可证](LICENSE)。示例数据和其他材料的授权范围见[材料授权说明](CONTENT-LICENSE.md)。
