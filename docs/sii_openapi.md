# SII OpenAPI 模型清单

题目方提供的 vllm 部署，OpenAI 兼容协议 + Bearer auth。
所有 endpoint 末尾加 `/v1` 后是 OpenAI SDK base_url。

**⚠️ API key 不写在此文件**——所有 key 通过环境变量传，**严禁 commit 进 git**。

## 我们用到的两个（命题指定）

| 角色 | model | base_url | key 环境变量 |
|---|---|---|---|
| **测试方案侧** (Oracle-C / generator) | `ds-v4-pro` | `https://o8kjqm58o8ogcm5ek8aggddkb5ggk8dp.openapi-sj.sii.edu.cn/v1` | `TESTER_LLM_API_KEY` |
| **被测系统侧** (SUT 内 LLM) | `ds-v4-flash` | `https://ds-v4-flash-w8a8-vllm-ascend.openapi-sj.sii.edu.cn/v1` | `TARGET_LLM_API_KEY` |

## 其他可用模型（暂未用到，留底）

| model | base_url |
|---|---|
| `glm5.1-w4a8-4maas` (200K) | `https://cbpecq8oomh5cpbbk9gm5ck85cbpoaoe.openapi-sj.sii.edu.cn/v1` |
| `Qwen3.5-397B-A17B-w4a8-mtp` (1M) | `https://poa8q9p9be88cde9kaggb5occdmgcdam.openapi-sj.sii.edu.cn/v1` |
| `kimi-k2.6-w4a8` (256K) | `https://jqdmppbopbaacp9ajcaqem88gqobcd9m.openapi-sj.sii.edu.cn/v1` |
| `MiniMax-M2.7-w8a8` (192K) | `https://hqdaoabjb89cc5gkkp59me9h9e5dpkhm.openapi-sj.sii.edu.cn/v1` |

每个 endpoint 用各自的 API key（题目方文档列出），不一定共用。

## 调用模板

```bash
export INF_API_KEY="<key>"
curl https://<endpoint>/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $INF_API_KEY" \
  -d '{
    "model": "<model name>",
    "messages": [{"role":"user","content":"..."}]
  }'
```

## 可选参数

- `"chat_template_kwargs": {"thinking": true/false}` —— DS / Kimi 系列控制 thinking effort
  默认开（DS pro 默认关，需显式 `true` 开）
- `"chat_template_kwargs": {"enable_thinking": false}` —— GLM / Qwen 系列关闭 thinking
- `"temperature"` / `"top_p"` / `"max_tokens"` —— 标准 OpenAI 参数

## 在 auto_tester 里怎么用

`auto_tester/config.py` 的 `for_target()` / `for_tester()` 默认走 sii_flash / sii_pro：

```bash
export TARGET_LLM_API_KEY="<flash key from 题目方文档>"
export TESTER_LLM_API_KEY="<pro key from 题目方文档>"
```

base_url 和 model name 已写在 `_PRESETS`，无需额外 export。
若临时切到其他 model：
```bash
export TARGET_LLM_BACKEND=ollama   # 走 qwen2.5-coder:7b 本地
```

## 注意

- key 不入 git（靠环境变量传；本目录 docs/ 在 .gitignore 里加规则也可，但更稳的做法是文件本身不写 key）
- 当前 pipeline 完全离线（mock_llm），endpoint 配上不立刻有效；v0.4 上 Oracle-C / generator 时才真用
