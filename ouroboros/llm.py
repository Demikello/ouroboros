from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional, Tuple
DEFAULT_MAIN_MODEL = "gpt-4.1"
DEFAULT_CODE_MODEL = "gpt-4.1"
DEFAULT_LIGHT_MODEL = "gpt-4.1-mini"
DEFAULT_VISION_MODEL = "gpt-4.1"

log = logging.getLogger(__name__)

def normalize_reasoning_effort(value: str, default: str = "medium") -> str:
    allowed = {"none", "minimal", "low", "medium", "high", "xhigh"}
    v = str(value or "").strip().lower()
    return v if v in allowed else default

def reasoning_rank(value: str) -> int:
    order = {"none": 0, "minimal": 1, "low": 2, "medium": 3, "high": 4, "xhigh": 5}
    return int(order.get(str(value or "").strip().lower(), 3))

def add_usage(total: Dict[str, Any], usage: Dict[str, Any]) -> None:
    for k in ("prompt_tokens", "completion_tokens", "total_tokens", "cached_tokens", "cache_write_tokens"):
        total[k] = int(total.get(k) or 0) + int(usage.get(k) or 0)
    if usage.get("cost") is not None:
        total["cost"] = float(total.get("cost") or 0) + float(usage["cost"])

def fetch_openrouter_pricing() -> Dict[str, Tuple[float, float, float]]:
    return {}

def _normalize_model_name(model: str) -> str:
    if "/" in (model or ""):
        return model.split("/")[-1]
    return model

class LLMClient:
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self._base_url = base_url
        self._client = None

    def _get_client(self):
        if self._client is None:
            from openai import OpenAI
            if not self._api_key:
                raise RuntimeError("OPENAI_API_KEY not set")
            if self._base_url:
                self._client = OpenAI(api_key=self._api_key, base_url=self._base_url)
            else:
                self._client = OpenAI(api_key=self._api_key)
        return self._client

    def chat(
        self,
        messages: List[Dict[str, Any]],
        model: str,
        tools: Optional[List[Dict[str, Any]]] = None,
        reasoning_effort: str = "medium",
        max_tokens: int = 4096,
        tool_choice: str = "auto",
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        client = self._get_client()
        model_n = _normalize_model_name(model)

        kwargs: Dict[str, Any] = {
            "model": model_n,
            "messages": messages,
            "max_tokens": max_tokens,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = tool_choice

        resp = client.chat.completions.create(**kwargs)
        d = resp.model_dump()
        usage = d.get("usage") or {}
        choices = d.get("choices") or [{}]
        msg = (choices[0] if choices else {}).get("message") or {}

        usage.setdefault("prompt_tokens", 0)
        usage.setdefault("completion_tokens", 0)
        usage.setdefault("total_tokens", 0)

        return msg, usage

    def vision_query(
        self,
        prompt: str,
        images: List[Dict[str, Any]],
        model: str = "gpt-4.1",
        max_tokens: int = 1024,
        reasoning_effort: str = "low",
    ) -> Tuple[str, Dict[str, Any]]:
        content: List[Dict[str, Any]] = [{"type": "text", "text": prompt}]
        for img in images:
            if "url" in img:
                content.append({"type": "image_url", "image_url": {"url": img["url"]}})
            elif "base64" in img:
                mime = img.get("mime", "image/png")
                content.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{img['base64']}"}})
        messages = [{"role": "user", "content": content}]
        msg, usage = self.chat(messages=messages, model=model, tools=None, max_tokens=max_tokens)
        return (msg.get("content") or ""), usage

    def default_model(self) -> str:
        return os.environ.get("OUROBOROS_MODEL", DEFAULT_MAIN_MODEL)

    def available_models(self) -> List[str]:
        main = os.environ.get("OUROBOROS_MODEL", DEFAULT_MAIN_MODEL)
        code = os.environ.get("OUROBOROS_MODEL_CODE", DEFAULT_CODE_MODEL)
        light = os.environ.get("OUROBOROS_MODEL_LIGHT", DEFAULT_LIGHT_MODEL)
        models = [main]
        for m in (code, light):
            if m and m not in models:
                models.append(m)
        return models
