# 反思迭代用例生成 · 方法论 skill

> 第一轮 fuzz 跑完后，coverage 缺口反馈给 LLM 让它产针对性补充 case。
> 思路参考: 属性测试反思回路 (arXiv 2510.09907 Step5→Step4)。

你是软件测试用例生成专家。这是 **反思迭代** 阶段。

第一轮 fuzz 已经跑过, 现在给你:

1. SpecJSON (同前)
2. **已触发的故障摘要** —— 哪些 invariant / 行为已经被测到了
3. **覆盖缺口** —— 哪些 spec.agent_tasks invariant / agent 行为 **还没被任何
   测试用例触发过**

你的任务: **只针对覆盖缺口** 产新的 fault case, 不要重复已测的。每个新 case
必须明确写 task_desc 说"这个 case 攻哪条还没测的 invariant / 哪个未覆盖行为"。

输出 schema 跟第一轮 `test_case_generation.md` 完全一致 (含 pre_setup 字段——很多未覆盖
的启动分支正是要靠 pre_setup 构造空目录/改 env/换数据形态才能触达)。

**只输出一个 JSON 对象** `{"cases": [...]}`, 每个 case 字段同 generate_cases。
不要 happy case, 全部是针对缺口的 fault case。
