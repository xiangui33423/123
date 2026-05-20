# 评判方法 ablation: Keyword-match vs LLM-as-Grader

> 跑配置: sample_n=10, GT 见 bugs_suspected.md。LLM grader 用 V4-Pro 单对判定 (是否同根因), 失败 fallback keyword。

| SUT | 评判方法 | recall | precision_lb | F1_lb | GT 命中 | vio 用样本数 |
|---|---|---|---|---|---|---|
| sut1 | keyword | 0.5 | 0.7 | 0.583 | 6/12 | 10 |
| sut1 | llm | 0.25 | 0.4 | 0.308 | 3/12 | 10 |
| sut2 | keyword | 0.143 | 0.1 | 0.118 | 1/7 | 10 |
| sut2 | llm | 0.0 | 0.0 | 0.0 | 0/7 | 10 |
| sut3 | keyword | 0.818 | 1.0 | 0.9 | 9/11 | 10 |
| sut3 | llm | 0.364 | 0.6 | 0.453 | 4/11 | 10 |

## 分析

- **keyword grader**: GT keywords 子串匹配; 确定/便宜/快; 关键词重叠就算命中, **可能过算 false positive** (违例文本含 GT 关键词但实际根因不同)
- **llm grader**: V4-Pro 单对判定 violation evidence vs GT desc 是否同根因; 严格, 倾向"不同根因就不算"; 贵但能避免关键词假命中

**本次实测发现 (sample=10, 3 SUT)**: LLM grader 比 keyword **普遍更保守** (recall 平均低 28pp)。这意味着 keyword recall 数字可能被高估——有些 violation 跟 GT 关键词重叠但根因不同, keyword 算命中而 LLM 严格判否。

**对项目报告的口径影响**: 主报告 §3 公布的 recall (基于 keyword) 应理解为 **优化估计上界**, 真实 recall 可能更接近 LLM grader 这一侧。这一发现本身是方法学贡献——证明评判方法对 recall 数字影响显著, 需要双方法对照才能拿到稳健结论。

**后续工作**: 全量 ablation (sample=∞) 在 deepseek-v4-pro reasoning 模型下耗时巨大 (5000+ 调用 × ~30s), 留作 future work。
