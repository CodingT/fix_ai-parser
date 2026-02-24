# FIX AI — Phase 2: Step-by-Step Implementation Plan

## Overview

This plan builds on top of the Phase 1 `fix_parser` codebase. All existing functionality remains intact. We are adding a new `app/ai/` module with a **multi-provider AI client** and extending the UI with an AI Analysis panel.

**Pre-requisite:** An API key for at least one supported AI provider. See `.env.example` for all options.

---

## Phase 2 Implementation Steps

### Step 1: Environment & Dependency Setup
**Estimated time: ~20 minutes**

- [ ] Add new dependencies to `requirements.txt`:
  ```
  openai>=1.0.0          # Used for OpenAI + all compatible providers
  anthropic>=0.20.0      # Used only when AI_PROVIDER=anthropic
  python-dotenv>=1.0.0   # Load .env into environment on startup
  ```
- [ ] Install new packages:
  ```bash
  pip install -r requirements.txt
  ```
- [ ] Create `.env` file (do **not** commit — add to `.gitignore`):
  ```env
  AI_PROVIDER=openai
  AI_API_KEY=sk-...
  AI_MODEL=gpt-4o
  AI_MAX_TOKENS=1500
  ```
- [ ] Create `.env.example` with examples for every provider:
  ```env
  # OpenAI:    AI_PROVIDER=openai    AI_API_KEY=sk-...         AI_MODEL=gpt-4o
  # DeepSeek:  AI_PROVIDER=deepseek  AI_API_KEY=sk-...         AI_MODEL=deepseek-chat
  # Grok:      AI_PROVIDER=grok      AI_API_KEY=xai-...        AI_MODEL=grok-2-latest
  # Gemini:    AI_PROVIDER=gemini    AI_API_KEY=AIza...        AI_MODEL=gemini-2.0-flash
  # Anthropic: AI_PROVIDER=anthropic AI_API_KEY=sk-ant-...    AI_MODEL=claude-3-5-sonnet-20241022
  # Ollama:    AI_PROVIDER=ollama    AI_API_KEY=ollama         AI_MODEL=llama3.2
  ```
- [ ] Add `.env` to `.gitignore`

---

### Step 2: Rule-Based Anomaly Detector
**Estimated time: ~1 hour**

Create `app/ai/anomaly_detector.py`. Runs **before** any LLM call — fast, deterministic, zero API cost.

- [ ] Define `Anomaly` Pydantic model in `schemas.py`:
  ```python
  class Anomaly(BaseModel):
      type: str           # e.g. "order_rejected", "sequence_gap"
      message_index: int  # which message triggered it
      description: str    # human-readable explanation
      severity: str       # "error" | "warning" | "info"
  ```

- [ ] Implement `detect_anomalies(messages: list[ParsedMessage]) -> list[Anomaly]`:

  | Rule | Detection Logic | Severity |
  |------|-----------------|----------|
  | **Sequence gap** | MsgSeqNum (tag 34) is not consecutive | warning |
  | **Rejected order** | MsgType=3 or OrdStatus=8 present | error |
  | **Unexpected logout** | 35=5 without preceding 35=A | error |
  | **Unfilled order** | New Order (35=D) with no matching ExecReport | warning |
  | **Duplicate ClOrdID** | Same ClOrdID on two separate New Orders | error |
  | **Order Cancel Reject** | MsgType=9 detected | warning |
  | **Missing required tag** | e.g., 35=D without tag 55 (Symbol) | error |

- [ ] Write unit tests in `tests/test_ai.py`

---

### Step 3: Prompt Builder
**Estimated time: ~1 hour**

Create `app/ai/prompt_builder.py`.

- [ ] Implement `build_system_prompt() -> str`:
  - Persona: "You are a senior FIX protocol engineer and trading systems expert..."
  - Output format instructions (plain English, bullet points for issues)
  - Instruction to be concise and actionable

- [ ] Implement `build_user_prompt(messages, anomalies, analysis_type) -> str`:
  - Converts `ParsedMessage` list → compact single-line-per-message:
    ```
    [1] D  | 10:15:30 | CLIENT1→BROKER | New Order Single | ClOrdID=ORD-1 | Buy 100 AAPL Limit 175.50
    [2] 8  | 10:15:30 | BROKER→CLIENT1 | Exec Report | OrdStatus=New
    ```
  - Appends pre-detected anomalies as structured bullet points
  - Adds the analysis question based on `analysis_type`:

  | `analysis_type` | Question sent to LLM |
  |-----------------|----------------------|
  | `session_summary` | "Give a plain-English summary of this FIX session" |
  | `anomaly_scan` | "Identify and explain all issues, and suggest fixes" |
  | `reject_explainer` | "Explain why messages were rejected and how to resolve them" |
  | `lifecycle_trace` | "Trace the full lifecycle of each order by ClOrdID" |

- [ ] Truncate large sessions to max 200 messages, add a note in the prompt if truncated

---

### Step 4: Multi-Provider AI Client
**Estimated time: ~1.5 hours**

This is the core abstraction that makes the system provider-agnostic.

#### 4a. Abstract Base Class — `app/ai/providers/base.py`
```python
from abc import ABC, abstractmethod
from typing import AsyncGenerator

class AIProvider(ABC):
    @abstractmethod
    async def complete(self, system_prompt: str, user_prompt: str) -> str: ...

    @abstractmethod
    async def stream(self, system_prompt: str, user_prompt: str) -> AsyncGenerator[str, None]: ...
```

#### 4b. OpenAI-Compatible Adapter — `app/ai/providers/openai_provider.py`
Covers: **OpenAI, DeepSeek, Grok, Gemini (compat), Ollama**
```python
class OpenAICompatProvider(AIProvider):
    def __init__(self, api_key: str, base_url: str, model: str, max_tokens: int):
        self.client = openai.AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.max_tokens = max_tokens
```
- [ ] Implement `complete()` — non-streaming chat completions call
- [ ] Implement `stream()` — streaming via `create(stream=True)`, yields each token chunk
- [ ] Error handling: `AuthenticationError`, `RateLimitError`, `APIConnectionError`

#### 4c. Anthropic Adapter — `app/ai/providers/anthropic_provider.py`
```python
class AnthropicProvider(AIProvider):
    def __init__(self, api_key: str, model: str, max_tokens: int):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model
```
- [ ] Implement `complete()` using `client.messages.create()`
- [ ] Implement `stream()` using `client.messages.stream()`
- [ ] Map Anthropic's response format to match the common interface

#### 4d. Provider Factory — `app/ai/ai_client.py`
- [ ] Implement `get_ai_provider() -> AIProvider`:
  - Reads `AI_PROVIDER`, `AI_API_KEY`, `AI_MODEL`, `AI_BASE_URL`, `AI_MAX_TOKENS` from env
  - Returns the correct adapter based on `AI_PROVIDER` value
  - If provider is unrecognised, raise a clear `ValueError` with available options
- [ ] Implement `get_provider_info() -> dict` — returns `{provider, model, configured}` for the `/api/config` endpoint

---

### Step 5: Main AI Orchestrator
**Estimated time: ~30 minutes**

Create `app/ai/analyzer.py` — ties everything together.

- [ ] Implement `analyze(messages, analysis_type) -> AnalysisResult`:
  ```python
  async def analyze(messages, analysis_type):
      anomalies = detect_anomalies(messages)
      provider = get_ai_provider()
      system_prompt = build_system_prompt()
      user_prompt = build_user_prompt(messages, anomalies, analysis_type)
      summary = await provider.complete(system_prompt, user_prompt)
      return AnalysisResult(summary=summary, anomalies=anomalies, ...)
  ```

- [ ] Implement `analyze_stream(messages, analysis_type) -> AsyncGenerator[str, None]`:
  - Yields anomalies first as a structured JSON chunk, then streams LLM tokens

---

### Step 6: New API Endpoints
**Estimated time: ~45 minutes**

Extend `app/main.py`:

- [ ] **`POST /api/analyze`** — full batch analysis, returns `AnalysisResult`
- [ ] **`POST /api/analyze/stream`** — SSE streaming analysis
- [ ] **`GET /api/config`** — returns active provider info (used by UI to display badge):
  ```json
  { "provider": "deepseek", "model": "deepseek-chat", "configured": true }
  ```

- [ ] Add new Pydantic models to `schemas.py`:
  - `AnalyzeRequest` — `messages: list[ParsedMessage]` + `analysis_type: str`
  - `AnalysisResult` — `summary`, `anomalies`, `lifecycle`, `provider`, `model`

- [ ] Write API tests in `tests/test_ai.py` (mock the `AIProvider` interface, not individual provider SDKs — this makes tests provider-independent)

---

### Step 7: Frontend — AI Analysis Panel
**Estimated time: ~2-3 hours**

- [ ] **`index.html`** — add a new AI panel below the timeline/detail section:
  ```html
  <section class="panel ai-panel">
      <div class="panel-header">
          <h2>AI Analysis</h2>
          <span id="ai-provider-badge" class="badge"><!-- populated by /api/config --></span>
          <select id="analysis-type">
              <option value="session_summary">Session Summary</option>
              <option value="anomaly_scan">Anomaly Scan</option>
              <option value="reject_explainer">Reject Explainer</option>
              <option value="lifecycle_trace">Lifecycle Trace</option>
          </select>
          <button id="btn-analyze">Analyse ▶</button>
      </div>
      <div id="anomaly-list"></div>
      <div id="ai-output"></div>
  </section>
  ```

- [ ] **`app.js`** additions:
  - On page load: `GET /api/config` → populate provider badge
  - `handleAnalyze()` — POST to `/api/analyze/stream`, consume SSE
  - `handleSSE(response)` — read event stream, append tokens to `#ai-output` with blinking cursor
  - `renderAnomalies(anomalies)` — render list with severity icons (❌ error / ⚠ warning / ℹ info)
  - Graceful degradation: if `configured: false` from `/api/config`, disable Analyse button and show "Configure an AI provider in .env to enable analysis"

- [ ] **`style.css`** additions:
  - `.ai-panel` styling (full-width below bottom section)
  - Provider badge (shows current AI in use)
  - Streaming text animation (blinking `▌` cursor)
  - Anomaly severity colors (red/yellow/blue)

---

### Step 8: Docker & Deployment Update
**Estimated time: ~15 minutes**

- [ ] No `Dockerfile` code changes needed — API keys are passed at runtime, never baked into the image:
  ```bash
  # Run with any provider using environment variables:
  docker run -p 8000:8000 \
    -e AI_PROVIDER=deepseek \
    -e AI_API_KEY=sk-... \
    -e AI_MODEL=deepseek-chat \
    docker.io/abocman/fix-ai:0.2
  ```

- [ ] Update `README.md` with Phase 2 setup, per-provider examples, and Docker run command
- [ ] Rebuild image and push: `docker.io/abocman/fix-ai:0.2`

---

### Step 9: Testing & Polish
**Estimated time: ~1 hour**

- [ ] Test all `analysis_type` options with a real FIX session against at least 2 providers
- [ ] Verify `AnthropicProvider` streams correctly (Anthropic has a slightly different streaming format)
- [ ] Test Ollama with a local model (no API key required — great for offline use)
- [ ] Test graceful degradation when `AI_API_KEY` is blank
- [ ] Test SSE streaming on slow connections (large sessions)
- [ ] Ensure switching provider in `.env` + restart works cleanly with no code changes

---

## Implementation Order

```
Step 1 → Step 2 → Step 3 → Step 4 → Step 5 → Step 6 → Step 7 → Step 8 → Step 9
Env     Anomaly  Prompt   Multi-   Orchestr  API      Frontend  Docker   Polish
Setup   Detect   Builder  Provider  ator     Endpoints  UI
                          Client
```

**Estimated total time: ~9-11 hours**

---

## Dependencies Added in Phase 2

```
openai>=1.0.0           # OpenAI SDK — also used for DeepSeek, Grok, Gemini, Ollama
anthropic>=0.20.0       # Anthropic Claude SDK
python-dotenv>=1.0.0    # Load .env file into environment
```
