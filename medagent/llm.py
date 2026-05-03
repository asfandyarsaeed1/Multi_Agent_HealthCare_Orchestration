"""Shared LLM model config for all medagent agents.

Mirrors the wiring in medagent/PythonDay14Handoff_is_enabled_LLM.py:
  - env var:  Qwen_API_KEY  (an OpenRouter sk-or-v1-... key)
  - base_url: https://openrouter.ai/api/v1
  - model:    openrouter/free  (overridable via LLM_MODEL)

Single `model` object exported. Switch models/keys by editing only the .env.
"""

from __future__ import annotations

import logging
import os

from agents import AsyncOpenAI, OpenAIChatCompletionsModel, set_tracing_disabled
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())
logger = logging.getLogger(__name__)

# Suppress SDK warning when OPENAI_API_KEY isn't actually used (sample does this)
os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY", "")

# Disable auto-tracing — SDK was POSTing to api.openai.com/v1/traces/ingest after
# every LLM call, which intermittently hangs on Windows (insufficient_quota OPENAI key).
# Tracing is observability only; turning it off doesn't affect agent behaviour.
set_tracing_disabled(True)

_API_KEY = os.getenv("Qwen_API_KEY") or os.getenv("OPENROUTER_API_KEY")
if not _API_KEY or "..." in _API_KEY:
    raise RuntimeError(
        "No real OpenRouter key found. Uncomment Qwen_API_KEY in .env "
        "or set OPENROUTER_API_KEY=sk-or-v1-..."
    )

client = AsyncOpenAI(
    api_key=_API_KEY,
    base_url="https://openrouter.ai/api/v1",
    default_headers={
        "HTTP-Referer": "http://localhost",
        "X-Title": "MedAgent",
    },
)

_MODEL_NAME = os.getenv("LLM_MODEL", "openrouter/free")
logger.info("LLM provider=OpenRouter model=%s", _MODEL_NAME)

model = OpenAIChatCompletionsModel(model=_MODEL_NAME, openai_client=client)
