"""
Dataset Search — parses Dataset/cs_knowledge_database.html and answers
questions when the API is unavailable.

FIXES:
  1. Added acronym expansion so short queries like "what is ML?", "explain OS",
     "BST in DSA" correctly map to full topic names before scoring.
  2. Lowered dataset match threshold from 4.0 → 3.0 to reduce false negatives.
"""

import re
import os

_DATASET_PATH = os.path.join(
    os.path.dirname(__file__), "..", "Dataset", "cs_knowledge_database.html"
)

_dataset: list[dict] | None = None

# ── FIX: Acronym expansion table ─────────────────────────────────────────────
# Short acronyms were being ignored (len < 4 filter in _score) or
# not matching any topic word, causing correct dataset entries to be skipped.
_ACRONYMS = {
    "os":    "operating system",
    "db":    "database",
    "dbms":  "database management system",
    "dsa":   "data structures algorithms",
    "cn":    "computer network networks",
    "oop":   "object oriented programming",
    "ml":    "machine learning",
    "ai":    "artificial intelligence",
    "dp":    "dynamic programming",
    "bst":   "binary search tree",
    "cpu":   "central processing unit",
    "ram":   "random access memory",
    "api":   "application programming interface",
    "tcp":   "transmission control protocol",
    "ip":    "internet protocol",
    "dns":   "domain name system",
    "http":  "hypertext transfer protocol",
    "sql":   "structured query language",
    "cv":    "computer vision",
    "nlp":   "natural language processing",
    "hci":   "human computer interaction",
    "toc":   "theory of computation",
}


def _expand_acronyms(query: str) -> str:
    """Replace known CS acronyms with their full forms before scoring."""
    words = query.lower().split()
    expanded = []
    for w in words:
        clean = re.sub(r'\W', '', w)  # strip punctuation
        expanded.append(_ACRONYMS.get(clean, w))
    return " ".join(expanded)


# ── Dataset loader ────────────────────────────────────────────────────────────

def _extract_string(text: str, key: str) -> str:
    m = re.search(key + r'\s*:\s*"((?:[^"\\]|\\.)*)"', text)
    return m.group(1) if m else ""


def _extract_array(text: str, key: str) -> list[str]:
    m = re.search(key + r'\s*:\s*\[(.*?)\]', text, re.DOTALL)
    if not m:
        return []
    return re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))


def _load_dataset() -> list[dict]:
    global _dataset
    if _dataset is not None:
        return _dataset

    with open(_DATASET_PATH, "r", encoding="utf-8") as f:
        html = f.read()

    start = html.find("const data = [")
    end   = html.find("];\n", start)
    if start == -1 or end == -1:
        _dataset = []
        return _dataset

    block = html[start + len("const data = [") : end + 1]

    entries = []
    depth = 0
    entry_start = None
    for i, ch in enumerate(block):
        if ch == "{":
            if depth == 0:
                entry_start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and entry_start is not None:
                chunk = block[entry_start : i + 1]
                entries.append({
                    "id":        int(re.search(r'\bid\s*:\s*(\d+)', chunk).group(1))
                                 if re.search(r'\bid\s*:\s*(\d+)', chunk) else 0,
                    "category":  _extract_string(chunk, "category"),
                    "title":     _extract_string(chunk, "title"),
                    "desc":      _extract_string(chunk, "desc"),
                    "topics":    _extract_array(chunk, "topics"),
                    "resources": _extract_array(chunk, "resources"),
                })
                entry_start = None

    _dataset = entries
    return _dataset


# ── Scoring ───────────────────────────────────────────────────────────────────

def _word_overlap(query_words: set[str], text_words: set[str]) -> float:
    score = 0.0
    for qw in query_words:
        for tw in text_words:
            if qw == tw:
                score += 1.0
            elif len(qw) >= 4 and (tw.startswith(qw) or qw.startswith(tw)):
                score += 0.5
    return score


def _score(entry: dict, query: str) -> float:
    q = query.lower()
    words = set(re.findall(r'\w+', q))
    noise = {"what", "is", "are", "the", "a", "an", "explain", "how", "does",
             "do", "tell", "me", "about", "define", "definition", "of", "in"}
    words -= noise

    if not words:
        return 0.0

    score = 0.0
    title  = entry.get("title", "").lower()
    desc   = entry.get("desc", "").lower()
    cat    = entry.get("category", "").lower()
    topics = entry.get("topics", [])

    title_words = set(re.findall(r'\w+', title))
    desc_words  = set(re.findall(r'\w+', desc))
    cat_words   = set(re.findall(r'\w+', cat))

    common = {"system", "computer", "systems", "science", "engineering"}
    specific_words = {w for w in words - common if len(w) >= 4}
    if specific_words and any(w in title for w in specific_words):
        score += 4.0

    word_best: dict[str, float] = {w: 0.0 for w in words}
    cooccurrence_bonus = 0.0

    for t in topics:
        t_lower = t.lower()
        t_words = set(re.findall(r'\w+', t_lower))

        for w in words:
            w_score = 0.0
            for tw in t_words:
                if w == tw:
                    w_score += 3.0
                elif len(w) >= 4 and (tw.startswith(w) or w.startswith(tw)):
                    w_score += 1.5
            if len(w) >= 4 and w in t_lower:
                w_score += 1.0
            word_best[w] = max(word_best[w], w_score)

        matches = sum(1 for w in words if w in t_lower)
        if len(words) > 1 and matches >= max(2, len(words) * 0.75):
            cooccurrence_bonus = max(cooccurrence_bonus, matches * 3.0)

    score += sum(word_best.values())
    score += cooccurrence_bonus
    score += _word_overlap(words, title_words) * 1.0
    score += _word_overlap(words, desc_words)  * 0.5
    score += _word_overlap(words, cat_words)   * 0.3

    return score


# ── Public API ────────────────────────────────────────────────────────────────

def search(query: str) -> dict | None:
    """
    Find the best matching entry for the query.
    Returns the entry dict, or None if nothing relevant found.
    """
    entries = _load_dataset()
    if not entries:
        return None

    # FIX: Expand acronyms before scoring so "ML", "OS", "BST" etc. match correctly
    expanded_query = _expand_acronyms(query)

    scored = [(e, _score(e, expanded_query)) for e in entries]
    scored.sort(key=lambda x: x[1], reverse=True)

    best_entry, best_score = scored[0]

    # FIX: Lowered threshold from 4.0 → 3.0 to reduce false negatives
    if best_score < 3.0:
        return None

    return best_entry


def format_answer(entry: dict, mode: str = "short") -> str:
    """Format a dataset entry into a readable answer."""
    title     = entry.get("title", "Unknown")
    category  = entry.get("category", "")
    desc      = entry.get("desc", "")
    topics    = entry.get("topics", [])
    resources = entry.get("resources", [])

    if mode == "short":
        topic_preview = ", ".join(topics[:4])
        if len(topics) > 4:
            topic_preview += f", and {len(topics) - 4} more"
        return (
            f"[{category} > {title}]\n"
            f"{desc}\n\n"
            f"Key topics: {topic_preview}"
        )
    else:
        topic_list    = "\n".join(f"  • {t}" for t in topics)
        resource_list = "\n".join(f"  • {r}" for r in resources)
        return (
            f"[{category} > {title}]\n"
            f"{desc}\n\n"
            f"Core topics:\n{topic_list}\n\n"
            f"Recommended resources:\n{resource_list}"
        )