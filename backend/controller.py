"""
Controller — orchestrates the query pipeline:
  1. Greeting detection
  2. Out-of-scope detection  ← NEW: rejects non-CS questions before search
  3. Try local semantic search
  4. If low confidence → fall back to API
  5. If API unavailable → fall back to CS knowledge database
  6. Format and return the response

FIXES:
  - Added _clean_query() to strip filler phrases before search
  - Added _is_out_of_scope() to reject non-CS questions BEFORE they hit
    the search/dataset tiers. Without this, queries like "roadmap for frontend"
    were matching random dataset entries (e.g. Operating Systems) because the
    dataset search found loose keyword overlaps.
"""

import re

from backend.search_engine import SearchEngine
from backend.api_client import APIClient
from backend.formatter import Formatter
from backend import dataset_search


class Controller:
    def __init__(self):
        self.search_engine = SearchEngine()
        self.api_client = APIClient()
        self.formatter = Formatter()
        self._answer_mode = "short"  # "short" or "detailed"

    @property
    def answer_mode(self) -> str:
        return self._answer_mode

    @answer_mode.setter
    def answer_mode(self, mode: str):
        if mode in ("short", "detailed"):
            self._answer_mode = mode

    # ── Greeting detection ────────────────────────────────────────────────────
    _GREETINGS = {
        "hi", "hello", "hey", "hii", "helo", "sup", "yo",
        "good morning", "good afternoon", "good evening", "good night",
        "how are you", "how r u", "how are u", "whats up", "what's up",
        "thanks", "thank you", "ty", "thx", "bye", "goodbye", "see you",
        "ok", "okay", "cool", "nice", "great", "awesome",
    }

    _CAPABILITY_PATTERNS = re.compile(
        r'\b(how\s+can\s+you\s+help|what\s+can\s+you\s+do|what\s+do\s+you\s+know|'
        r'what\s+are\s+your\s+(capabilities|features|topics)|'
        r'help\s+me|how\s+do\s+you\s+work|what\s+is\s+this|'
        r'who\s+are\s+you|introduce\s+yourself|tell\s+me\s+about\s+yourself|'
        r'what\s+topics|which\s+topics|what\s+subjects)\b',
        re.IGNORECASE,
    )

    _CAPABILITY_RESPONSE = (
        "Here's what I can help you with:\n\n"
        "📚 Core CS Subjects:\n"
        "  • DSA — arrays, trees, graphs, sorting, DP, recursion\n"
        "  • OS — processes, threads, scheduling, memory, deadlock\n"
        "  • DBMS — SQL, normalization, transactions, indexing, ACID\n"
        "  • CN — OSI model, TCP/IP, DNS, HTTP, routing, sockets\n"
        "  • OOP — classes, inheritance, polymorphism, design patterns\n\n"
        "🤖 Advanced Topics:\n"
        "  • AI / Machine Learning — algorithms, models, evaluation\n"
        "  • Cybersecurity — encryption, threats, firewalls\n"
        "  • Compilers — lexing, parsing, code generation\n\n"
        "🗺️ Roadmaps:\n"
        "  • Data Science, Software Engineering, ML, FAANG interview prep\n\n"
        "💡 Tips:\n"
        "  • Toggle Short / Detailed for concise or in-depth answers\n"
        "  • Ask things like: \"What is BFS?\", \"Explain deadlock\", "
        "\"Difference between TCP and UDP\"\n\n"
        "Just type your question and I'll answer it!"
    )

    def _detect_greeting(self, text: str) -> str | None:
        """Return a canned response if the input is a greeting or capability query, else None."""
        t = text.lower().strip().rstrip("!.,?")

        # Capability / help queries
        if self._CAPABILITY_PATTERNS.search(t):
            return self._CAPABILITY_RESPONSE

        if t in self._GREETINGS:
            if t in ("hi", "hello", "hey", "hii", "helo"):
                return "Hello! I'm your CS-AI Assistant. Ask me anything about DSA, OS, DBMS, CN, OOP, or other CS concepts!"
            if t in ("how are you", "how r u", "how are u"):
                return "I'm doing great, thanks! Ready to answer your CS questions."
            if t in ("whats up", "what's up", "sup", "yo"):
                return "Hey! I'm here and ready. Ask me any Computer Science question!"
            if t in ("thanks", "thank you", "ty", "thx"):
                return "You're welcome! Feel free to ask more CS questions."
            if t in ("bye", "goodbye", "see you"):
                return "Goodbye! Come back anytime you have CS questions."
            if t in ("good morning", "good afternoon", "good evening", "good night"):
                return f"{t.title()}! I'm your CS-AI Assistant. What CS topic can I help you with today?"
            return "Hi there! Ask me a Computer Science question and I'll do my best to help."
        return None

    # ── Out-of-scope detection ────────────────────────────────────────────────
    # Words that appear in non-CS questions but have NO meaning inside any CS topic.
    # If a query contains these and no CS keyword, we reject it early —
    # before it hits search and returns a wrong answer.
    _NON_CS_TRIGGERS = {
        # career / learning meta
        "roadmap", "career", "salary", "job", "jobs", "interview",
        "resume", "portfolio", "internship", "hire", "hiring",
        "course", "courses", "certification", "bootcamp", "college",
        "university", "degree", "study", "learn", "learning", "tips",
        "advice", "tutorial", "youtube", "book", "books",

        # frontend/web tech (non-CS-concept words)
        "frontend", "backend", "fullstack", "html", "css", "react",
        "angular", "vue", "nodejs", "javascript", "typescript",
        "framework", "library", "bootstrap", "tailwind", "nextjs",
        "gatsby", "webpack", "vite", "npm", "yarn",
        "responsive", "figma", "canva",

        # general off-topic
        "weather", "news", "sports", "movie", "music", "food",
        "travel", "health", "fitness", "love", "relationship",
        "politics", "government", "religion", "finance", "stock",
        "crypto", "bitcoin", "recipe", "joke", "story", "poem",
    }

    # CS concept anchors — if ANY of these appear, the question is CS-related
    _CS_ANCHORS = {
        # data structures & algorithms
        "algorithm", "complexity", "recursion", "sorting", "searching",
        "tree", "graph", "array", "queue", "stack", "heap", "hash",
        "pointer", "linked", "list", "node", "trie", "bfs", "dfs",
        "dijkstra", "greedy", "dynamic", "backtracking", "segment",
        # OS
        "process", "thread", "deadlock", "semaphore", "mutex",
        "scheduling", "paging", "virtual", "kernel", "interrupt",
        "cache", "memory", "fragmentation", "thrashing", "context",
        # DBMS
        "database", "sql", "query", "normalization", "transaction",
        "index", "join", "acid", "nosql", "schema", "relation",
        "primary", "foreign", "trigger", "view", "cursor",
        # CN
        "network", "protocol", "tcp", "udp", "ip", "dns", "http",
        "socket", "router", "packet", "bandwidth", "latency",
        "firewall", "subnet", "osi", "handshake", "encryption",
        # OOP
        "class", "object", "inheritance", "polymorphism", "encapsulation",
        "abstraction", "interface", "constructor", "overloading",
        "overriding", "instantiation",
        # AI/ML
        "machine", "neural", "model", "training", "overfitting",
        "regression", "classification", "clustering", "gradient",
        # Cybersecurity
        "cipher", "authentication", "vulnerability", "exploit",
        "malware", "cryptography", "firewall",
        # Compilers
        "compiler", "interpreter", "parser", "lexer", "grammar",
        "automaton", "turing", "token",
        # Common acronyms
        "os", "dbms", "dsa", "cn", "oop", "ml", "ai", "dp",
        "bst", "avl", "cpu", "ram", "api",
    }

    def _is_out_of_scope(self, text: str) -> str | None:
        """
        Return a polite refusal if the query is clearly non-CS, else None.

        Logic:
          - If ANY CS anchor word is present → allow through (return None)
          - If a non-CS trigger is present with NO CS anchor → refuse
        """
        words = set(re.findall(r'\w+', text.lower()))

        # CS anchor found → let it through
        if words & self._CS_ANCHORS:
            return None

        # Non-CS trigger found with no CS anchor → out of scope
        matched_triggers = words & self._NON_CS_TRIGGERS
        if matched_triggers:
            trigger = next(iter(matched_triggers))
            return (
                f"🤖 I'm a Computer Science concept assistant, so I can't help with '{trigger}'.\n\n"
                f"I can answer questions about:\n"
                f"  • DSA — arrays, trees, sorting, graphs, DP\n"
                f"  • OS — processes, threads, memory, scheduling\n"
                f"  • DBMS — SQL, normalization, transactions, indexing\n"
                f"  • CN — TCP/IP, OSI, DNS, HTTP, routing\n"
                f"  • OOP — classes, inheritance, polymorphism\n"
                f"  • AI/ML, Compilers, Cybersecurity\n\n"
                f"Try asking: \"What is deadlock?\" or \"Explain quicksort.\""
            )

        return None

    # ── Query cleaner ─────────────────────────────────────────────────────────
    _FILLER = re.compile(
        r'\b(tell\s+me\s+about|explain\s+me|explain|what\s+is|what\s+are|'
        r'define|describe|how\s+does|how\s+do|give\s+me|'
        r'i\s+want\s+to\s+know\s+about|can\s+you\s+explain|'
        r'what\s+do\s+you\s+mean\s+by|meaning\s+of|definition\s+of|'
        r'brief\s+me\s+on|brief\s+about|tell\s+about)\b',
        re.IGNORECASE,
    )

    def _clean_query(self, text: str) -> str:
        """Strip filler phrases so the core concept reaches the embedder."""
        cleaned = self._FILLER.sub("", text)
        cleaned = cleaned.strip(" ?.,!")
        return cleaned if cleaned else text.strip()

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def initialize(self):
        """Pre-load dataset and embeddings (call once at startup)."""
        self.search_engine.load()

    # ── Main pipeline ─────────────────────────────────────────────────────────

    def ask(self, question: str) -> dict:
        """
        Process a user question.
        Returns: {
            "answer": str,
            "source": "local" | "api" | "dataset",
            "topic": str | None,
            "score": float | None,
        }
        """
        question = question.strip()
        if not question:
            return {
                "answer": "Please enter a question.",
                "source": "local",
                "topic": None,
                "score": None,
            }

        # Step 0: Greetings
        greeting = self._detect_greeting(question)
        if greeting:
            return {
                "answer": greeting,
                "source": "local",
                "topic": None,
                "score": None,
            }

        # Step 1: Reject out-of-scope questions BEFORE hitting any search tier.
        #         This is the fix for "roadmap for frontend" returning OS answer.
        out_of_scope = self._is_out_of_scope(question)
        if out_of_scope:
            return {
                "answer": out_of_scope,
                "source": "local",
                "topic": None,
                "score": None,
            }

        # Step 2: Clean filler phrases for better embedding similarity
        cleaned = self._clean_query(question)

        # Step 3: Local semantic search
        result = self.search_engine.search(cleaned)

        if result is not None:
            entry = result["entry"]
            answer = self.formatter.format_local(
                entry, mode=self._answer_mode, score=result["score"]
            )
            return {
                "answer": answer,
                "source": "local",
                "topic": entry.get("topic"),
                "score": result["score"],
            }

        # Step 4: API fallback (original phrasing works better for LLMs)
        api_response = self.api_client.ask(question, mode=self._answer_mode)

        # Step 5: Dataset fallback if API is unavailable
        if api_response.startswith("⚠️"):
            ds_entry = dataset_search.search(cleaned)
            if ds_entry is not None:
                answer = dataset_search.format_answer(ds_entry, mode=self._answer_mode)
                return {
                    "answer": answer,
                    "source": "dataset",
                    "topic": ds_entry.get("title"),
                    "score": None,
                }
            return {
                "answer": (
                    "⚠️ No matching answer found in local knowledge base or dataset.\n\n"
                    "Try rephrasing your question, or ask about:\n"
                    "DSA, OS, DBMS, CN, OOP, AI/ML, Cybersecurity, or Compilers."
                ),
                "source": "dataset",
                "topic": None,
                "score": None,
            }

        answer = self.formatter.format_api(api_response, mode=self._answer_mode)
        return {
            "answer": answer,
            "source": "api",
            "topic": None,
            "score": None,
        }