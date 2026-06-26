"""Free-model LLM adapter for Groq and OpenRouter.

The app refuses paid OpenRouter models by default. OpenRouter free models are
selected dynamically from /api/v1/models so the list can change over time.
Groq usage is assumed to be within your Groq free-tier limits.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class LLMError(RuntimeError):
    pass


@dataclass
class LLMConfig:
    provider: str = "auto"  # auto|openrouter|groq|none
    model: str | None = None
    temperature: float = 0.4
    max_tokens: int = 900


FREE_OPENROUTER_PREFERENCE = (
    "qwen",
    "deepseek",
    "meta-llama",
    "mistral",
    "google/gemma",
    "nousresearch",
)


def _request_json(url: str, *, method: str = "GET", headers: dict[str, str] | None = None, body: dict[str, Any] | None = None, timeout: int = 60) -> Any:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise LLMError(f"HTTP {e.code} from {url}: {detail[:500]}") from e
    except Exception as e:  # pragma: no cover - network/environment specific
        raise LLMError(f"Request failed for {url}: {e}") from e


def openrouter_models() -> list[dict[str, Any]]:
    data = _request_json("https://openrouter.ai/api/v1/models", timeout=30)
    return list(data.get("data", []))


def _is_zero(value: Any) -> bool:
    try:
        return float(value) == 0.0
    except Exception:
        return str(value).strip() in {"0", "0.0", "0.000000"}


def is_openrouter_model_free(model: dict[str, Any]) -> bool:
    model_id = str(model.get("id", ""))
    pricing = model.get("pricing") or {}
    textual_free = _is_zero(pricing.get("prompt", "1")) and _is_zero(pricing.get("completion", "1"))
    # Many OpenRouter community free models are explicitly suffixed :free.
    return model_id.endswith(":free") or textual_free


def choose_free_openrouter_model() -> str:
    free = [m for m in openrouter_models() if is_openrouter_model_free(m)]
    if not free:
        raise LLMError("OpenRouter returned no free models. Try Groq or set AUTOVID_LLM_PROVIDER=none.")

    def score(model: dict[str, Any]) -> tuple[int, int, str]:
        mid = str(model.get("id", "")).lower()
        context = int(model.get("context_length") or 0)
        pref = next((i for i, token in enumerate(FREE_OPENROUTER_PREFERENCE) if token in mid), 99)
        return (pref, -context, mid)

    return sorted(free, key=score)[0]["id"]


def validate_openrouter_free_model(model_id: str) -> None:
    if os.getenv("AUTOVID_ALLOW_PAID_MODELS", "").lower() in {"1", "true", "yes"}:
        raise LLMError("AUTOVID_ALLOW_PAID_MODELS is disabled for this project; only free models are allowed.")
    matches = [m for m in openrouter_models() if m.get("id") == model_id]
    if not matches:
        # If OpenRouter cannot list it but it is suffixed :free, allow it.
        if model_id.endswith(":free"):
            return
        raise LLMError(f"OpenRouter model '{model_id}' was not found in the model list.")
    if not is_openrouter_model_free(matches[0]):
        raise LLMError(f"Refusing paid OpenRouter model '{model_id}'. Use a model ending in :free or omit the model.")


def resolve_config(provider: str | None = None, model: str | None = None) -> LLMConfig:
    provider = (provider or os.getenv("AUTOVID_LLM_PROVIDER") or "auto").lower()
    model = model or os.getenv("AUTOVID_MODEL")
    if provider == "none":
        return LLMConfig(provider="none", model=None)
    if provider == "auto":
        if os.getenv("OPENROUTER_API_KEY"):
            provider = "openrouter"
        elif os.getenv("GROQ_API_KEY"):
            provider = "groq"
        else:
            return LLMConfig(provider="none", model=None)
    if provider == "openrouter":
        if not os.getenv("OPENROUTER_API_KEY"):
            raise LLMError("OPENROUTER_API_KEY is missing.")
        model = model or os.getenv("OPENROUTER_MODEL") or choose_free_openrouter_model()
        validate_openrouter_free_model(model)
    elif provider == "groq":
        if not os.getenv("GROQ_API_KEY"):
            raise LLMError("GROQ_API_KEY is missing.")
        # Groq has free developer limits tied to your account. Override if Groq changes availability.
        model = model or os.getenv("GROQ_MODEL") or "llama-3.1-8b-instant"
    else:
        raise LLMError(f"Unknown provider '{provider}'. Use auto, openrouter, groq, or none.")
    return LLMConfig(provider=provider, model=model)


def chat(prompt: str, *, system: str = "You are a concise YouTube strategy assistant.", provider: str | None = None, model: str | None = None, temperature: float = 0.4, max_tokens: int = 900) -> str:
    cfg = resolve_config(provider, model)
    if cfg.provider == "none":
        raise LLMError("No free LLM provider configured. Set OPENROUTER_API_KEY/GROQ_API_KEY or use --no-ai.")
    messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    if cfg.provider == "openrouter":
        data = _request_json(
            "https://openrouter.ai/api/v1/chat/completions",
            method="POST",
            headers={
                "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
                "HTTP-Referer": "https://local.autovid.zero-cost",
                "X-Title": "AutoVId Zero Cost",
            },
            body={"model": cfg.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens},
        )
    else:
        data = _request_json(
            "https://api.groq.com/openai/v1/chat/completions",
            method="POST",
            headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
            body={"model": cfg.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens},
        )
    try:
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        raise LLMError(f"Unexpected LLM response shape: {data}") from e


def cheap_summary(text: str, max_chars: int = 700) -> str:
    """No-AI fallback summary: first meaningful sentences, clipped."""
    import re

    cleaned = re.sub(r"\s+", " ", text).strip()
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    out = " ".join(sentences[:5]) or cleaned
    return out[:max_chars]
