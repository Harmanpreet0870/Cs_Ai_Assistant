# CS-AI Assistant

A hybrid desktop AI assistant for Computer Science concepts. Uses **local semantic search** for fast answers, falls back to a **CS knowledge database** when no API is configured, or any **LLM API** when available.

---

## Features

- **3-tier answer engine**: Local Q&A → LLM API → HTML knowledge database
- **80 Q&A entries** covering OS, DBMS, DSA, CN, OOP, AI/ML, Cybersecurity, Compilers, and more
- **CS Knowledge Database**: 16 CS topic cards parsed from `Dataset/cs_knowledge_database.html` used as offline fallback
- **Greeting & small-talk handling**: Responds naturally to hi, hello, thanks, bye, etc.
- **Short / Detailed toggle**: Switch answer depth on the fly
- **Dark / Light theme**: One-click toggle
- **Animated chat UI**: Fade-in messages, typing indicator, smooth scrolling
- **Flexible API**: Supports OpenAI, Gemini, Anthropic, or any OpenAI-compatible endpoint
- **Source badge**: Every answer shows whether it came from Local, API, or Dataset

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

> Requires **PyQt6 6.7.1** (not 6.10+). First run downloads the `all-MiniLM-L6-v2` model (~80 MB) automatically.

### 2. Configure API (optional — needed only for LLM fallback)

Edit `config/user_config.json`:

```json
{
    "provider": "openai",
    "api_key": "sk-...",
    "model": "gpt-3.5-turbo"
}
```

Supported providers: `openai`, `gemini`, `anthropic`, `custom`

Or set environment variables:
```bash
export OPENAI_API_KEY="sk-..."
export LLM_PROVIDER="openai"
```

> If no API key is set, the app automatically falls back to the local CS knowledge database — no internet required.

### 3. Run

```bash
python app.py
```

---

## How It Works

```
User question
     │
     ├─► Greeting detection (hi, thanks, bye…) ──► Canned response
     │
     ├─► Local semantic search (knowledge.json)
     │      similarity ≥ 0.60 ──► Local answer  [📚 Local]
     │
     ├─► LLM API call (if key configured)
     │      success ──────────────────────────► API answer   [🌐 API]
     │
     └─► CS Knowledge Database fallback
            (Dataset/cs_knowledge_database.html) ► Dataset answer [📖 Dataset]
```

---

## Project Structure

```
cs-ai-assistant/
├── app.py                      # Entry point
├── requirements.txt
├── config/
│   ├── settings.py             # All configuration (threshold, model, etc.)
│   └── user_config.json        # Your API key & provider
├── data/
│   └── knowledge.json          # 80 Q&A pairs (add more here!)
├── Dataset/
│   └── cs_knowledge_database.html  # 16 CS topic cards (offline fallback)
├── model/
│   ├── embedding_model.py      # Sentence-transformers wrapper
│   └── similarity.py           # Cosine similarity
├── backend/
│   ├── controller.py           # Main orchestrator (3-tier pipeline)
│   ├── search_engine.py        # Local semantic search
│   ├── api_client.py           # LLM API fallback
│   ├── dataset_search.py       # HTML dataset parser & keyword search
│   └── formatter.py            # Short/detailed formatting
└── ui/
    ├── main_window.py          # Main window + theming
    ├── chat_widget.py          # Chat bubbles + source badges + animations
    ├── toggle_switch.py        # Short/Detailed animated toggle
    └── styles.qss              # Extra stylesheet overrides
```

---

## Knowledge Base

`data/knowledge.json` contains **80 Q&A entries** across these topics:

| Topic | Coverage |
|-------|----------|
| DSA | Arrays, linked lists, stacks, queues, trees, BST, heap, hash table, sorting (quicksort, merge sort), searching (binary search, BFS, DFS), Dijkstra, DP, recursion, greedy, trie, pointers, space complexity |
| OS | Process, thread, deadlock, virtual memory, paging, CPU scheduling, context switching, semaphore, mutex, thrashing, file system, OS overview |
| DBMS | Normalization, primary/foreign key, ACID, SQL JOIN, indexing, transactions, views, NoSQL, SQL overview, database overview |
| CN | OSI model, TCP vs UDP, DNS, HTTP, TCP handshake, IP address, subnetting, routing, firewall, encryption, socket, network overview, internet |
| OOP | Encapsulation, inheritance, polymorphism, abstraction, class/object, overloading, overriding, interface, constructor, design patterns, OOP overview |
| General | Algorithm, data structure, array, compiler, AI, machine learning, cybersecurity, cloud computing |

### Adding More Q&A

Add entries to `data/knowledge.json`:

```json
{
    "id": 81,
    "topic": "DSA",
    "question": "What is a segment tree?",
    "answer_short": "A segment tree is a binary tree for efficient range queries and updates.",
    "answer_detailed": "A segment tree stores intervals or segments and allows querying..."
}
```

The embedding model re-encodes all questions on startup — new entries are picked up automatically.

---

## CS Knowledge Database (Offline Fallback)

When the API is unavailable, answers are drawn from `Dataset/cs_knowledge_database.html`, which covers 16 CS topic cards:

- Mathematics for CS, Theory of Computation
- Data Structures & Algorithms, Programming Languages
- Operating Systems, Computer Architecture, Computer Networks, Distributed Systems
- Database Systems, Software Engineering, Human-Computer Interaction
- Artificial Intelligence, Machine Learning, Computer Vision
- Cybersecurity, Compilers & Interpreters

Each card includes a description, list of subtopics, and recommended learning resources.

---

## Configuration Reference

| Setting | File | Default | Description |
|---------|------|---------|-------------|
| `SIMILARITY_THRESHOLD` | `config/settings.py` | `0.60` | Min cosine similarity for a local match |
| `EMBEDDING_MODEL` | `config/settings.py` | `all-MiniLM-L6-v2` | Sentence-transformer model |
| `DEFAULT_THEME` | `config/settings.py` | `dark` | UI theme on startup |
| `provider` | `config/user_config.json` | `openai` | LLM provider |
| `api_key` | `config/user_config.json` | — | Your API key |
| `model` | `config/user_config.json` | `gpt-3.5-turbo` | Model name |

---

## Known Notes

- **PyQt6 version**: Use `6.7.1`. Version `6.10+` requires a newer MSVC runtime and may fail with a DLL error on Windows.
- **HF Hub warning**: The `unauthenticated requests` warning from HuggingFace is harmless. Set `HF_TOKEN` env variable to suppress it.
- **BertModel UNEXPECTED key**: The `embeddings.position_ids` warning is harmless and can be ignored.

---

**Built with** PyQt6 · sentence-transformers · NumPy
