# FIX AI — Phase 2: Architecture & Design

## Overview

Phase 2 builds **on top of** the Phase 1 FIX Parser codebase (cloned from `fix_parser`). The goal is to layer AI analysis capabilities onto the existing parsing and UI foundation without breaking any of Phase 1's functionality.

A key design principle is **provider-agnosticism**: the system supports multiple LLM providers (OpenAI, Gemini, DeepSeek, Grok, Ollama, Anthropic) via a single unified interface. Switching providers requires only a `.env` change — no code changes.

---

## High-Level Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        Browser (Client)                           │
│                                                                   │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────────────────┐  │
│  │ Input Panel  │  │  Timeline   │  │     Detail Panel          │  │
│  │ (Paste/Upload│  │   Panel     │  │  (Tag Breakdown)          │  │
│  └──────┬──────┘  └──────▲──────┘  └────────▲─────────────────┘  │
│         │                │                   │                    │
│         │                │          ┌─────────────────────────┐   │
│         │                │          │  AI Analysis Panel (NEW) │   │
│         │                │          │  - Provider selector     │   │
│         │                │          │  - Analysis type picker  │   │
│         │                │          │  - Anomalies detected    │   │
│         │                │          │  - Streaming LLM output  │   │
│         │                │          └─────────────────────────┘   │
│         ▼                │                                         │
│  ┌───────────────────────────────────────────────────────────┐    │
│  │          JavaScript (fetch / SSE / DOM manipulation)       │    │
│  └───────────────────────────────┬────────────────────────────┘   │
└──────────────────────────────────┼─────────────────────────────── ┘
                                   │  HTTP / SSE
                                   ▼
┌──────────────────────────────────────────────────────────────────┐
│                        FastAPI Backend                            │
│                                                                   │
│  ┌───────────────┐  ┌─────────────┐  ┌────────────────────────┐  │
│  │ /api/parse    │  │ /api/analyze│  │ /api/analyze/stream    │  │
│  │ (unchanged)   │  │ (batch AI)  │  │ (streaming SSE)  (NEW) │  │
│  └───────────────┘  └──────┬──────┘  └──────────┬─────────────┘  │
│                            │                     │                │
│                            ▼                     ▼                │
│                   ┌────────────────────────────────────┐          │
│                   │       AI Analyzer Engine (NEW)      │          │
│                   │  - AnomalyDetector (rule-based)     │          │
│                   │  - PromptBuilder                    │          │
│                   │  - AIClient (multi-provider)        │          │
│                   └──────────────┬─────────────────────┘          │
│                                  │                                │
│                    ┌─────────────┼──────────────┐                 │
│                    ▼             ▼               ▼                 │
│             ┌──────────┐ ┌──────────┐   ┌────────────┐            │
│             │ OpenAI   │ │ DeepSeek │   │   Gemini   │  ...more   │
│             │ GPT-4o   │ │ Grok     │   │  Anthropic │            │
│             │(external)│ │ Ollama   │   │ (external) │            │
│             └──────────┘ └──────────┘   └────────────┘            │
└──────────────────────────────────────────────────────────────────┘
```

---

## Supported AI Providers

| Provider | Compatibility | Base URL | Notes |
|----------|--------------|----------|-------|
| **OpenAI** | Native | `https://api.openai.com/v1` | Default; GPT-4o, GPT-4o-mini |
| **DeepSeek** | OpenAI-compatible | `https://api.deepseek.com/v1` | Uses `openai` SDK, very cost-effective |
| **Grok (xAI)** | OpenAI-compatible | `https://api.x.ai/v1` | Uses `openai` SDK |
| **Gemini** | OpenAI-compatible | `https://generativelanguage.googleapis.com/v1beta/openai/` | Uses `openai` SDK via Google's compat layer |
| **Ollama** | OpenAI-compatible | `http://localhost:11434/v1` | Local models, no API key needed |
| **Anthropic** | Native (different SDK) | `https://api.anthropic.com` | Uses `anthropic` SDK; adapter pattern |

For all **OpenAI-compatible** providers, the same `openai` Python SDK is reused — only `base_url`, `api_key`, and `model` differ. Anthropic uses a separate SDK but is wrapped behind the same interface.

---

## Directory Structure Changes

New files and folders added to the Phase 1 base:

```
fix_ai/
├── app/
│   ├── main.py                    # Add /api/analyze* routes
│   ├── ai/                        # NEW: AI analysis module
│   │   ├── __init__.py
│   │   ├── analyzer.py            # Main orchestrator
│   │   ├── prompt_builder.py      # Assembles LLM prompts from parsed data
│   │   ├── anomaly_detector.py    # Rule-based pre-screening before LLM
│   │   ├── ai_client.py           # Multi-provider AI client (unified interface)
│   │   └── providers/             # Per-provider adapter implementations
│   │       ├── __init__.py
│   │       ├── base.py            # Abstract base class: AIProvider
│   │       ├── openai_provider.py # OpenAI + all OpenAI-compatible providers
│   │       └── anthropic_provider.py  # Anthropic-specific adapter
│   ├── models/
│   │   └── schemas.py             # Add AnalyzeRequest + AnalysisResult models
│   └── static/
│       ├── index.html             # Add AI Analysis panel
│       ├── css/style.css          # Style AI panel + streaming text
│       └── js/app.js              # Add SSE handler + AI panel rendering
│
├── .env                           # NOT committed — user's actual keys
├── .env.example                   # Committed — template for all providers
├── requirements.txt               # Add: openai>=1.0, anthropic>=0.20, python-dotenv>=1.0
└── tests/
    └── test_ai.py                 # NEW: tests for AI analyzer module
```

---

## New API Endpoints

### `POST /api/analyze`
Sends a full set of parsed FIX messages to the LLM for analysis. Returns a structured JSON response (non-streaming). Best for short sessions (<50 messages).

**Request:**
```json
{
  "messages": [ /* array of ParsedMessage objects from Phase 1 */ ],
  "analysis_type": "session_summary"
}
```
`analysis_type` options: `session_summary` | `anomaly_scan` | `lifecycle_trace` | `reject_explainer`

**Response:**
```json
{
  "analysis_type": "session_summary",
  "provider": "deepseek",
  "model": "deepseek-chat",
  "summary": "This 4-message FIX session represents a complete order lifecycle...",
  "anomalies": [
    { "type": "order_rejected", "message_index": 3, "description": "Order rejected due to unknown symbol." }
  ],
  "lifecycle": [
    { "clordid": "ORD-99881", "events": [1, 2, 3] }
  ]
}
```

### `POST /api/analyze/stream`
Same as above but uses **Server-Sent Events (SSE)** to stream each token as it is generated.

### `GET /api/config`
Returns which AI provider is currently active (for the UI to display):
```json
{ "provider": "deepseek", "model": "deepseek-chat", "configured": true }
```

---

## AI Module Components

### 1. `providers/base.py` — Abstract Provider Interface

```python
class AIProvider(ABC):
    @abstractmethod
    async def complete(self, system_prompt: str, user_prompt: str) -> str: ...

    @abstractmethod
    async def stream(self, system_prompt: str, user_prompt: str) -> AsyncGenerator[str, None]: ...
```

All providers implement this interface. The rest of the system only ever uses `AIProvider` — it never knows which provider is beneath.

### 2. `providers/openai_provider.py` — OpenAI-Compatible Adapter

Covers: **OpenAI, DeepSeek, Grok, Gemini (compat mode), Ollama**

```python
class OpenAICompatProvider(AIProvider):
    def __init__(self, api_key: str, base_url: str, model: str):
        self.client = openai.AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    async def complete(self, system_prompt, user_prompt) -> str:
        # standard chat completions call

    async def stream(self, system_prompt, user_prompt) -> AsyncGenerator[str, None]:
        # streaming chat completions call
```

### 3. `providers/anthropic_provider.py` — Anthropic Adapter

Covers: **Claude 3.5 Sonnet, Claude 3 Haiku**, etc.

```python
class AnthropicProvider(AIProvider):
    def __init__(self, api_key: str, model: str):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model
    # Translates Anthropic's messages API to the same AIProvider interface
```

### 4. `ai_client.py` — Provider Factory

Reads config from environment and returns the correct `AIProvider` implementation:

```python
def get_ai_provider() -> AIProvider:
    provider = os.getenv("AI_PROVIDER", "openai").lower()

    if provider == "anthropic":
        return AnthropicProvider(...)
    else:
        # All others use OpenAI-compatible adapter
        base_urls = {
            "openai":   "https://api.openai.com/v1",
            "deepseek": "https://api.deepseek.com/v1",
            "grok":     "https://api.x.ai/v1",
            "gemini":   "https://generativelanguage.googleapis.com/v1beta/openai/",
            "ollama":   "http://localhost:11434/v1",
        }
        return OpenAICompatProvider(
            api_key=os.getenv("AI_API_KEY", ""),
            base_url=os.getenv("AI_BASE_URL", base_urls.get(provider, "")),
            model=os.getenv("AI_MODEL", "gpt-4o"),
        )
```

### 5. `anomaly_detector.py` — Rule-Based Pre-Screen

Runs fast, deterministic checks *before* calling the LLM:

| Rule | Description |
|------|-------------|
| Sequence gap | MsgSeqNum (34) jumps unexpectedly |
| Order rejected | MsgType=3 (Reject) or OrdStatus=8 found |
| Session terminated unexpectedly | Logout (35=5) without prior Logon |
| Missing required tag | Critical tags absent for a given MsgType |
| Duplicate ClOrdID | Same ClOrdID appears on two unrelated New Orders |
| Unfilled order | Order placed but no corresponding Execution Report |

### 6. `prompt_builder.py` — LLM Context Formatter

Converts the structured `ParsedMessage` list into a compact, token-efficient text representation for the LLM:

```
System: You are a FIX protocol expert. Analyse the following FIX session and explain
what is happening in plain English. Identify any issues.

Session (4 messages, FIX 4.2):
[1] D  | 10:15:30 | CLIENT1→BROKER | New Order Single | ClOrdID=ORD-99881 | Buy 100 AAPL @ 175.50 Limit
[2] 8  | 10:15:30 | BROKER→CLIENT1 | Execution Report | OrdStatus=New
[3] 8  | 10:15:31 | BROKER→CLIENT1 | Execution Report | OrdStatus=Filled | LastPx=175.50 LastQty=100
[4] 9  | 10:15:32 | BROKER→CLIENT1 | Order Cancel Reject | Reason="Invalid Price"

Pre-detected anomalies:
- Message 4: Order Cancel Reject received — reason: Invalid Price

User question: Summarise this session and explain any issues.
```

---

## UI Changes

### New "AI Analysis" Panel

```
┌─────────────────────────────────────────────────────────────────┐
│ AI ANALYSIS          [deepseek / deepseek-chat ▾]  [Analyse ▶]  │
├─────────────────────────────────────────────────────────────────┤
│ Analysis: [Session Summary ▾]                                    │
│                                                                  │
│ ⚠  Anomalies Detected (1):                                       │
│    • Msg #4: Order Cancel Reject — reason: Invalid Price         │
│                                                                  │
│ 💬 AI Summary:                                                   │
│ This session shows a complete order lifecycle for AAPL.          │
│ A New Order Single was sent at 10:15:30 and fully filled at      │
│ 175.50. A subsequent cancel attempt was rejected...▌             │
└─────────────────────────────────────────────────────────────────┘
```

The panel shows the active **provider + model** badge so the user always knows which AI is responding.

---

## Configuration

A `.env` file (never committed) controls the AI provider. `.env.example` is committed as a reference:

```env
# ── AI Provider Configuration ────────────────────────────────────
# Choose one of: openai | deepseek | grok | gemini | ollama | anthropic
AI_PROVIDER=openai

# API key for your chosen provider
AI_API_KEY=

# Model name (must be valid for your chosen provider)
AI_MODEL=gpt-4o

# Optional: override the provider base URL (leave blank to use defaults)
AI_BASE_URL=

# Max tokens the LLM will generate
AI_MAX_TOKENS=1500

# ── Provider Quick-Start Examples ────────────────────────────────
# OpenAI:    AI_PROVIDER=openai    AI_API_KEY=sk-...         AI_MODEL=gpt-4o
# DeepSeek:  AI_PROVIDER=deepseek  AI_API_KEY=sk-...         AI_MODEL=deepseek-chat
# Grok:      AI_PROVIDER=grok      AI_API_KEY=xai-...        AI_MODEL=grok-2-latest
# Gemini:    AI_PROVIDER=gemini    AI_API_KEY=AIza...        AI_MODEL=gemini-2.0-flash
# Anthropic: AI_PROVIDER=anthropic AI_API_KEY=sk-ant-...    AI_MODEL=claude-3-5-sonnet-20241022
# Ollama:    AI_PROVIDER=ollama    AI_API_KEY=ollama         AI_MODEL=llama3.2
```
