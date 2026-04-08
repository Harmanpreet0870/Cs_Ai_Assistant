"""
API Client — flexible LLM fallback supporting OpenAI, Gemini, Anthropic, or custom.
"""

import json
import urllib.request
import urllib.error
from config.settings import get_api_config, SYSTEM_PROMPT


class APIClient:
    def __init__(self):
        self.config = get_api_config()

    def ask(self, question: str, mode: str = "short") -> str:
        """
        Send question to configured LLM API.
        mode: 'short' or 'detailed'
        Returns the answer string.
        """
        provider = self.config["provider"]
        api_key = self.config["api_key"]

        if not api_key or api_key == "YOUR_API_KEY_HERE":
            return (
                "⚠️ API key not configured.\n"
                "Set your key in config/user_config.json or as an environment variable."
            )

        length_hint = (
            "Answer in 1-2 sentences."
            if mode == "short"
            else "Give a detailed explanation with examples."
        )
        user_prompt = f"{question}\n\n({length_hint})"

        try:
            if provider == "openai" or provider == "custom":
                return self._call_openai_compatible(user_prompt, api_key)
            elif provider == "gemini":
                return self._call_gemini(user_prompt, api_key)
            elif provider == "anthropic":
                return self._call_anthropic(user_prompt, api_key)
            else:
                return f"⚠️ Unknown provider: {provider}"
        except Exception as e:
            return f"⚠️ API error: {str(e)}"

    # ── OpenAI / OpenAI-compatible ────────────────────────────────────────
    def _call_openai_compatible(self, prompt: str, api_key: str) -> str:
        url = self.config["base_url"]
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }
        body = json.dumps({
            "model": self.config["model"],
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 1024,
            "temperature": 0.5,
        }).encode()

        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"].strip()

    # ── Google Gemini ─────────────────────────────────────────────────────
    def _call_gemini(self, prompt: str, api_key: str) -> str:
        model = self.config["model"]
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/"
            f"models/{model}:generateContent?key={api_key}"
        )
        body = json.dumps({
            "contents": [{"parts": [{"text": f"{SYSTEM_PROMPT}\n\n{prompt}"}]}]
        }).encode()
        headers = {"Content-Type": "application/json"}

        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    # ── Anthropic ─────────────────────────────────────────────────────────
    def _call_anthropic(self, prompt: str, api_key: str) -> str:
        url = self.config["base_url"]
        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        }
        body = json.dumps({
            "model": self.config["model"],
            "max_tokens": 1024,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": prompt}],
        }).encode()

        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
        return data["content"][0]["text"].strip()
