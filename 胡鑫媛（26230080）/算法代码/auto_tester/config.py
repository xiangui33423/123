"""LLM 后端配置。开发用自己的 key，评测换成 DeepSeek V4。

环境变量：
    TESTER_LLM_BACKEND   openai | deepseek | ollama | sii    (默认 deepseek)
    TESTER_LLM_MODEL     模型名
    TESTER_LLM_API_KEY   key
    TESTER_LLM_BASE_URL  自定义 base_url（可选，覆盖 backend 默认）

也可直接用 get_config(backend="openai", model="gpt-4o-mini") 显式传参。
"""
import os
from typing import Any


_PRESETS = {
    "openai":     {"base_url": None,                                                       "model": "gpt-4o-mini"},
    "deepseek":   {"base_url": "https://api.deepseek.com/v1",                              "model": "deepseek-chat"},
    "ollama":     {"base_url": "http://localhost:11434/v1",                                "model": "qwen2.5-coder:7b"},
    # 题目指定：SII 学院 OpenAPI 部署（vllm + OpenAI 兼容协议 + Bearer auth）
    # 可选额外参数 chat_template_kwargs={"thinking": true/false} 控制 thinking effort
    "sii_pro":    {"base_url": "https://o8kjqm58o8ogcm5ek8aggddkb5ggk8dp.openapi-sj.sii.edu.cn/v1",
                   "model": "ds-v4-pro"},              # 测试方案侧（Oracle-C / generator）
    "sii_flash":  {"base_url": "https://ds-v4-flash-w8a8-vllm-ascend.openapi-sj.sii.edu.cn/v1",
                   "model": "ds-v4-flash"},            # 被测系统侧（SUT 内 LLM）
    # 商业 API 中转 (boyuerichdata one-api 网关); model/key/base_url 均由 env 覆盖
    "commercial": {"base_url": "https://apicz.boyuerichdata.com/v1",
                   "model": "deepseek-v4-pro"},
}


def get_config(backend: str | None = None,
               model: str | None = None,
               api_key: str | None = None,
               base_url: str | None = None,
               **extra: Any) -> dict:
    backend = backend or os.getenv("TESTER_LLM_BACKEND", "deepseek")
    if backend not in _PRESETS:
        raise ValueError(f"unknown backend {backend!r}, expected {list(_PRESETS)}")
    preset = _PRESETS[backend]

    model    = model    or os.getenv("TESTER_LLM_MODEL")    or preset["model"]
    api_key  = api_key  or os.getenv("TESTER_LLM_API_KEY")  or ("ollama" if backend == "ollama" else None)
    base_url = base_url or os.getenv("TESTER_LLM_BASE_URL") or preset["base_url"]

    if backend != "ollama" and not api_key:
        raise RuntimeError(f"{backend}: set TESTER_LLM_API_KEY or pass api_key=")

    entry: dict = {"model": model, "api_key": api_key}
    if base_url:
        entry["base_url"] = base_url
    return {
        "config_list": [entry],
        "temperature": extra.get("temperature", 0.1),
        "seed": extra.get("seed", 42),
        "timeout": extra.get("timeout", 120),
    }


def for_target(role: str = "main") -> dict:
    """被测系统 (SUT) 用的配置。命题指定 DeepSeek V4 flash + qwen2.5-coder:7b 本地。
    默认 sii_flash，环境变量 TARGET_LLM_BACKEND 可覆盖（如改 ollama 走本地 qwen）。

    **必须显式传 model / api_key / base_url**——否则 get_config 内部 fallback 会读
    TESTER_LLM_MODEL 等 tester 侧 env，让 TARGET 配置串到 TESTER 端（model 名漏）。
    real 模式跑 SUT 时这条 bug 直接 404，mock 模式因为 mock_llm 拦截永远发现不了。"""
    backend = os.getenv("TARGET_LLM_BACKEND", "sii_flash")
    return get_config(backend=backend,
                      model=os.getenv("TARGET_LLM_MODEL"),
                      api_key=os.getenv("TARGET_LLM_API_KEY"),
                      base_url=os.getenv("TARGET_LLM_BASE_URL"))


def for_tester(role: str = "judge") -> dict:
    """测试方案用的配置。命题指定 DeepSeek V4 pro。
    默认 sii_pro，环境变量 TESTER_LLM_BACKEND 可覆盖。"""
    backend = os.getenv("TESTER_LLM_BACKEND", "sii_pro")
    return get_config(backend=backend,
                      model=os.getenv("TESTER_LLM_MODEL"),
                      api_key=os.getenv("TESTER_LLM_API_KEY"),
                      base_url=os.getenv("TESTER_LLM_BASE_URL"))


if __name__ == "__main__":
    import json
    print(json.dumps(get_config(backend="ollama"), indent=2))
