"""
Settings & Configuration
Supports: OpenAI, Google Gemini, Anthropic, or any OpenAI-compatible API.
"""

import os
import json

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
KNOWLEDGE_FILE = os.path.join(DATA_DIR, "knowledge.json")
USER_CONFIG_FILE = os.path.join(BASE_DIR, "config", "user_config.json")

# ─── Embedding / Search ──────────────────────────────────────────────────────
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
# FIX: Lowered from 0.60 → 0.42
# all-MiniLM-L6-v2 scores drop to 0.45–0.55 when phrasing differs slightly
# (e.g. "explain deadlock" vs "What is deadlock?"). 0.60 was causing valid
# questions to skip local search entirely and fall through to dataset/nothing.
SIMILARITY_THRESHOLD = 0.42

# ─── API Fallback (LLM) ──────────────────────────────────────────────────────
# Supported providers: "openai", "gemini", "anthropic", "custom"

DEFAULT_PROVIDER = "openai"

PROVIDER_DEFAULTS = {
    "openai": {
        "base_url": "https://api.openai.com/v1/chat/completions",
        "model": "gpt-3.5-turbo",
        "api_key_env": "OPENAI_API_KEY",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        "model": "gemini-pro",
        "api_key_env": "GEMINI_API_KEY",
    },
    "anthropic": {
        "base_url": "https://api.anthropic.com/v1/messages",
        "model": "claude-sonnet-4-20250514",
        "api_key_env": "ANTHROPIC_API_KEY",
    },
    "custom": {
        "base_url": "",
        "model": "",
        "api_key_env": "CUSTOM_API_KEY",
    },
}

# ─── UI Defaults ──────────────────────────────────────────────────────────────
DEFAULT_THEME = "dark"
DEFAULT_ANSWER_MODE = "short"

# ─── System Prompt ────────────────────────────────────────────────────────────
SYSTEM_PROMPT = (
    "You are a helpful Computer Science tutor. "
    "Answer only CS-related concept questions (OS, DBMS, DSA, CN, OOP). "
    "If the question is outside CS, politely decline. "
    "Be clear and concise."
)


def load_user_config() -> dict:
    if os.path.exists(USER_CONFIG_FILE):
        with open(USER_CONFIG_FILE, "r") as f:
            return json.load(f)
    return {}


def get_api_config() -> dict:
    user_cfg = load_user_config()
    provider = user_cfg.get("provider", os.getenv("LLM_PROVIDER", DEFAULT_PROVIDER))
    defaults = PROVIDER_DEFAULTS.get(provider, PROVIDER_DEFAULTS["custom"])
    api_key = user_cfg.get("api_key") or os.getenv(defaults["api_key_env"], "")
    return {
        "provider": provider,
        "base_url": user_cfg.get("base_url", defaults["base_url"]),
        "model": user_cfg.get("model", defaults["model"]),
        "api_key": api_key,
    }