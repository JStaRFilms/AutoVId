from __future__ import annotations

import json
import os

import requests
from dotenv import load_dotenv

from autovid.errors import AutoVidError
from autovid.models import LLMConfig


load_dotenv()


def _strip_code_fences(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```json"):
        stripped = stripped[7:]
    if stripped.startswith("```"):
        stripped = stripped[3:]
    if stripped.endswith("```"):
        stripped = stripped[:-3]
    return stripped.strip()


def _read_stub_response(config: LLMConfig) -> str:
    stub_file = os.environ.get("AUTOVID_LLM_STUB_FILE") or config.stub_file
    if not stub_file:
        raise AutoVidError("plan", "Stub LLM provider requires AUTOVID_LLM_STUB_FILE or llm.stub_file")
    return _strip_code_fences(open(stub_file, "r", encoding="utf-8").read())


def request_json_plan(system_prompt: str, user_prompt: str, config: LLMConfig) -> dict:
    provider = config.provider.lower()
    if provider == "stub":
        return json.loads(_read_stub_response(config))

    if provider == "groq":
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise AutoVidError("plan", "GROQ_API_KEY is required for Groq planning")
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}"}
    elif provider == "openrouter":
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            raise AutoVidError("plan", "OPENROUTER_API_KEY is required for OpenRouter planning")
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://local.autovid",
            "X-Title": "AutoVid",
        }
    else:
        raise AutoVidError("plan", "Unsupported LLM provider", {"provider": provider})

    response = requests.post(
        url,
        headers=headers,
        json={
            "model": config.model,
            "temperature": config.temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        },
        timeout=config.timeout_seconds,
    )
    if response.status_code != 200:
        raise AutoVidError("plan", "LLM request failed", {"status_code": response.status_code, "body": response.text[:1500]})

    payload = response.json()
    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as error:
        raise AutoVidError("plan", "LLM response did not include message content", {"payload": payload}) from error

    try:
        return json.loads(_strip_code_fences(content))
    except json.JSONDecodeError as error:
        raise AutoVidError("plan", "LLM returned invalid JSON", {"content": content[:1500]}) from error
