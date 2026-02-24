# FIX AI — Architecture & Component Design

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Browser (Client)                      │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐ │
│  │  Input Panel  │  │   Timeline   │  │   Detail Panel     │ │
│  │  (Paste/Upload)│  │   Panel      │  │   (Tag Breakdown)  │ │
│  └──────┬───────┘  └──────▲───────┘  └────────▲───────────┘ │
│         │                  │                    │             │
│         ▼                  │                    │             │
│  ┌──────────────────────────────────────────────────────────┐│
│  │              JavaScript (fetch / DOM manipulation)        ││
│  └──────────────────────────┬───────────────────────────────┘│
└─────────────────────────────┼────────────────────────────────┘
                              │  HTTP (JSON)
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI Backend                           │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐ │
│  │  Static File  │  │  /api/parse  │  │  /api/parse-file   │ │
│  │  Serving      │  │  (text input)│  │  (file upload)     │ │
│  └──────────────┘  └──────┬───────┘  └────────┬───────────┘ │
│                           │                    │             │
│                           ▼                    ▼             │
│                    ┌─────────────────────────────┐           │
│                    │     FIX Parser Engine        │           │
│                    │  - Message splitter          │           │
│                    │  - Tag=Value extractor       │           │
│                    │  - Dictionary lookup         │           │
│                    └─────────────┬───────────────┘           │
│                                  │                           │
│                                  ▼                           │
│                    ┌─────────────────────────────┐           │
│                    │    FIX Dictionary Service    │           │
│                    │  - Tag name lookup           │           │
│                    │  - Value enum description    │           │
│                    │  - Multi-version support     │           │
│                    └─────────────────────────────┘           │
└─────────────────────────────────────────────────────────────┘
```

---

## Directory Structure

```
fix_parser/
├── project_plan/              # This planning folder
│   ├── 01_project_overview.md
│   ├── 02_architecture.md
│   ├── 03_implementation_steps.md
│   ├── 04_fix_dictionary_spec.md
│   ├── 05_api_design.md
│   └── 06_ui_wireframe.md
│
├── app/                       # FastAPI application
│   ├── __init__.py
│   ├── main.py                # FastAPI app entry point, routes
│   ├── parser/
│   │   ├── __init__.py
│   │   ├── fix_parser.py      # Core FIX message parsing logic
│   │   └── fix_dictionary.py  # FIX tag & value dictionary service
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py         # Pydantic models for request/response
│   └── static/                # Frontend files served by FastAPI
│       ├── index.html         # Main HTML page
│       ├── css/
│       │   └── style.css      # Styles
│       └── js/
│           └── app.js         # Frontend JavaScript logic
│
├── data/
│   └── fix_dictionaries/      # FIX tag/value JSON dictionary files
│       ├── fix40.json
│       ├── fix42.json
│       ├── fix44.json
│       └── fix50.json
│
├── tests/                     # Unit & integration tests
│   ├── __init__.py
│   ├── test_parser.py
│   └── test_api.py
│
├── requirements.txt           # Python dependencies
├── README.md
└── .gitignore
```

---

## Component Descriptions

### 1. FastAPI Backend (`app/main.py`)

- Serves the static frontend files (HTML/CSS/JS)
- Exposes REST API endpoints for FIX message parsing
- Handles both text input and file upload scenarios
- CORS configured for local development

### 2. FIX Parser Engine (`app/parser/fix_parser.py`)

Core parsing logic:

| Function | Purpose |
|----------|---------|
| `detect_delimiter()` | Auto-detect SOH (`\x01`), pipe (`\|`), caret (`^A`), or other delimiters |
| `split_messages()` | Split a multi-message log into individual FIX messages |
| `parse_message()` | Parse a single FIX message into a list of `(tag, value)` tuples |
| `enrich_fields()` | Look up tag descriptions and value descriptions from the dictionary |

### 3. FIX Dictionary Service (`app/parser/fix_dictionary.py`)

- Loads FIX tag definitions from JSON files at startup
- Provides lookup methods:
  - `get_tag_name(tag_number)` → e.g., `35` → `"MsgType"`
  - `get_value_description(tag_number, value)` → e.g., `(35, "D")` → `"New Order - Single"`
- Supports multiple FIX versions (4.0, 4.2, 4.4, 5.0)
- Auto-detects FIX version from the `BeginString` tag (tag 8)

### 4. Pydantic Models (`app/models/schemas.py`)

```python
# Request
class ParseRequest:
    raw_text: str
    delimiter: str | None  # auto-detect if not provided

# Response — single parsed field
class ParsedField:
    tag: int
    tag_description: str
    value: str
    value_description: str | None

# Response — single parsed message
class ParsedMessage:
    message_index: int
    fix_version: str | None
    msg_type: str | None
    msg_type_description: str | None
    sender: str | None
    target: str | None
    timestamp: str | None
    client_order_id: str | None
    fields: list[ParsedField]

# Response — full parse result
class ParseResult:
    message_count: int
    messages: list[ParsedMessage]
```

### 5. Frontend (`app/static/`)

Three-panel layout inspired by the reference site:

- **Input Panel** (top): Textarea for pasting + file upload button + Parse/Clear buttons
- **Timeline Panel** (bottom-left): Summary table of all parsed messages
- **Detail Panel** (bottom-right): Full field breakdown of the selected message
