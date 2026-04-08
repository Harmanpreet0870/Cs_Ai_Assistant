"""
Formatter — selects short or detailed answer and formats for display.
"""


class Formatter:
    @staticmethod
    def format_local(entry: dict, mode: str = "short", score: float = 0.0) -> str:
        """Format a local dataset answer."""
        key = "answer_short" if mode == "short" else "answer_detailed"
        answer = entry.get(key, entry.get("answer_short", ""))
        topic = entry.get("topic", "")
        prefix = f"[{topic}] " if topic else ""
        return f"{prefix}{answer}"

    @staticmethod
    def format_api(response: str, mode: str = "short") -> str:
        """Format an API-generated answer."""
        return response
