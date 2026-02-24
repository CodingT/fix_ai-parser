# FIX AI — Project Overview

## Vision

**FIX AI** is a web-based FIX (Financial Information Exchange) message log parser and viewer with AI-powered analysis capabilities. The application enables financial technology professionals to quickly parse, understand, and troubleshoot FIX messages in a human-readable format.

## Project Phases

| Phase | Focus | Status |
|-------|-------|--------|
| **Phase 1** | Web GUI — FIX Message Parser & Viewer (`fix_parser`) | ✅ Complete |
| **Phase 2** | AI Analysis Integration (`fix_ai`) | 🔜 In Progress |

---

## Phase 1 — Web GUI: FIX Message Parser & Viewer ✅

### Problem Statement

FIX messages are transmitted as raw `tag=value` pairs separated by SOH (Start of Heading, `0x01`) delimiters, making them difficult to read and debug in their raw form. Financial professionals need a tool that:

1. Accepts raw FIX message text (pasted or uploaded)
2. Parses the `tag=value` pairs
3. Displays them in a human-readable table with:
   - **Tag Number** (e.g., `35`)
   - **Tag Description** (e.g., `MsgType`)
   - **Value** (e.g., `D`)
   - **Value Description** (e.g., `New Order - Single`)

### What Was Built

- FastAPI backend with `/api/parse` and `/api/parse-file` endpoints
- Auto-delimiter detection (SOH, pipe, caret, semicolon)
- FIX Dictionary covering FIX 4.2 and 4.4 with tag names and value enumerations
- Three-panel dark-theme web UI (Input / Timeline / Detail)
- Docker container published at `docker.io/abocman/fix-parser:0.1`

### Technology Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------| 
| **Backend** | Python 3.11+ / FastAPI | User preference; async, fast, modern Python web framework |
| **Frontend** | HTML / CSS / JavaScript | Simple, no build step needed; served by FastAPI |
| **FIX Parsing** | Custom parser + FIX dictionary JSON | Full control over parsing logic and tag lookups |
| **FIX Dictionary** | JSON files (FIX 4.2, FIX 4.4) | Sourced from open-source GitHub repos, covers tags + value enums |
| **File Upload** | FastAPI `UploadFile` | Native support for multipart file handling |
| **Deployment** | Docker / Podman | Containerized for easy deployment |

---

## Phase 2 — AI Analysis Integration 🔜

### Problem Statement

While Phase 1 makes FIX messages readable, it still requires the user to manually interpret what is happening. A senior FIX engineer looking at a session log needs to:
- Identify **why** an order was rejected
- Spot **sequence gaps** or **session-level issues**
- Understand the **full lifecycle** of a trade from NewOrder to Fill
- Get a plain-English **summary** of a complex multi-message flow

### Goals

1. **AI-powered message analysis** — send parsed messages to an LLM and receive a plain-English explanation of what is happening in the session
2. **Anomaly detection** — automatically surface problematic patterns (rejected orders, sequence resets, broken sessions, missing fills)
3. **Trade lifecycle reconstruction** — group related messages by ClOrdID and show the complete order journey
4. **Contextual suggestions** — explain *why* a reject occurred and what the fix might be

### Technology Stack Addition

| Layer | Technology | Rationale |
|-------|-----------|-----------| 
| **AI / LLM** | OpenAI API (GPT-4o) | Powerful, well-documented, widely available |
| **Prompt Engineering** | Structured system prompts | Pre-format parsed FIX data for LLM context |
| **Streaming** | Server-Sent Events (SSE) | Stream AI response tokens to the UI in real time |
| **Config** | `.env` / environment variables | Keep API keys out of source code |

---

## Non-Functional Requirements

- **Client-Side First**: Parsing should happen on the server but raw messages should never be persisted to disk
- **Performance**: Handle log files with thousands of messages
- **Responsiveness**: UI must work well on desktop screens (primary use case)
- **Security**: No data stored server-side; processing is ephemeral; API keys held server-side only
