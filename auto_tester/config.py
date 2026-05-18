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
    "openai":   {"base_url": None,                              "model": "gpt-4o-mini"},
    "deepseek": {"base_url": "https://api.deepseek.com/v1",     "model": "deepseek-chat"},
    "ollama":   {"base_url": "http://localhost:11434/v1",       "model": "qwen2.5-coder:7b"},
    "sii":      {"base_url": None,                              "model": "deepseek-v4-flash"},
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
    """被测系统用的配置。命题指定 V4 flash + qwen 本地。"""
    return get_config()


def for_tester(role: str = "judge") -> dict:
    """测试方案用的配置。命题指定 V4 pro。"""
    return get_config()


if __name__ == "__main__":
    import json
    print(json.dumps(get_config(backend="ollama"), indent=2))
