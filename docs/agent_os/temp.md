# agent

## what is agent
-->github,awesome-agent-papters
阅读优先级: 智能体演化，智能体协作，智能体构建

### 如何看论文-> 依赖AI
gemini 先给你写一个提示词：我现在要审稿一篇ai agent相关的论文，你能否帮我生成一下提示词
某一段文字，你没读懂->追问ai

codex/claude 先给你写一个skill,如何看论文 -> 直接阅读论文

### 看论文达到的效果
问题是什么->作者的insight是什么->作者是怎么做的->达到了什么样子的效果
问题：前人的问题 （重点关注）

A --> B --> C
  ｜—> D

insight：解决方法的关键点

## 怎么调度
调度：ai本身->智能体协作
AI A,B负责解决什么样的问题

GPU调度-> AI应用，多个AI代表多个应用，多个应用在多GPU之间是怎么调度的
看代码，让gemini deepresearch


## 与真实世界交互->工业扩展
agent 自己去搜东西

agent如何去调用命令行->MCP.....
agent如何模拟人类点击->paper

## 工作流程
agent是什么->工作流程

## 计算特征--> 手算
ai计算就是矩阵，向量计算
计算量，访存量非常容易算出来的

## agent runtime
假设我现在只有一块gpu，一块gpu在一段时间内只能跑一个ai应用，对于agent来说，如何调度他，才能使得ai agent运行效率最高

cpu A B C D E  10min/app
A->B... 50 min total E不公平，E花费50分钟

调度算法 1min/app 切换
每5min，所有应用都执行了一部分，所有应用完成时间近乎差不多->公平i

F 2h/app
F A B C D E

假设cpu调度GPU







