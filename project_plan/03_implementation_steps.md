# FIX AI — Step-by-Step Implementation Plan

## Phase 1: FIX Message Parser & Viewer

---

### Step 1: Project Setup
**Estimated time: ~30 minutes**

- [ ] Initialize Python virtual environment
- [ ] Create `requirements.txt` with dependencies:
  ```
  fastapi>=0.104.0
  uvicorn[standard]>=0.24.0
  python-multipart>=0.0.6    # required for file uploads
  pydantic>=2.0
  ```
- [ ] Create the directory structure as outlined in `02_architecture.md`
- [ ] Create `.gitignore` (Python defaults + venv, __pycache__, etc.)
- [ ] Create basic `README.md`

---

### Step 2: Build the FIX Dictionary
**Estimated time: ~1-2 hours**

- [ ] Research and download FIX tag dictionary JSON data from open-source sources:
  - `pierrechauvin/fix-protocol-dictionary-json` on GitHub (tags + names + types)
  - FIX 4.4 tags gist with value descriptions
  - OnixS / B2BITS references for value enumerations
- [ ] Create comprehensive JSON dictionary files under `data/fix_dictionaries/`:
  - Each file should contain:
    ```json
    {
      "version": "FIX.4.2",
      "fields": {
        "1":  { "name": "Account", "type": "String" },
        "8":  { "name": "BeginString", "type": "String" },
        "35": { "name": "MsgType", "type": "String",
                "values": {
                  "0": "Heartbeat",
                  "A": "Logon",
                  "D": "New Order - Single",
                  "8": "Execution Report",
                  ...
                }
              },
        ...
      }
    }
    ```
  - Priority versions: **FIX 4.2** and **FIX 4.4** (most commonly used in industry)
- [ ] Implement `fix_dictionary.py`:
  - Load JSON files at application startup
  - `get_tag_name(version, tag)` → returns tag name string
  - `get_tag_type(version, tag)` → returns data type
  - `get_value_description(version, tag, value)` → returns human-readable value meaning
  - Fallback: if exact version is not found, try the closest available version

---

### Step 3: Build the FIX Parser Engine
**Estimated time: ~1-2 hours**

- [ ] Implement `fix_parser.py` with the following functions:

  **3a. Delimiter Detection**
  - Auto-detect the delimiter used in the raw text
  - Support: SOH (`\x01`), pipe (`|`), caret (`^A`), semicolumn (`;`), tab, custom
  - Strategy: scan first 100 chars for known delimiters

  **3b. Message Splitting**
  - Split multi-message input into individual messages
  - A new message starts when `8=FIX.x.x` is encountered
  - Handle multi-line input (log files often have line breaks between messages)

  **3c. Single Message Parsing**
  - Split message by detected delimiter
  - For each field, split by `=` into `(tag, value)`
  - Validate: tag should be numeric; handle edge cases (empty values, malformed fields)

  **3d. Field Enrichment**
  - For each `(tag, value)` pair, look up from the dictionary:
    - Tag description (name)
    - Value description (for enumerated fields like MsgType, Side, OrdType, etc.)
  - Extract key summary fields: MsgType, SenderCompID, TargetCompID, SendingTime, ClOrdID

- [ ] Write unit tests for the parser (`tests/test_parser.py`):
  - Test delimiter detection with various formats
  - Test single message parsing
  - Test multi-message splitting
  - Test field enrichment with known tag/value combinations
  - Test edge cases: empty input, malformed messages, unknown tags

---

### Step 4: Build the FastAPI Backend
**Estimated time: ~1 hour**

- [ ] Implement `main.py`:

  **4a. Static File Serving**
  - Mount `/static` directory for frontend assets
  - Serve `index.html` at the root route `/`

  **4b. Text Parsing Endpoint**
  ```
  POST /api/parse
  Body: { "raw_text": "8=FIX.4.2|...", "delimiter": null }
  Response: ParseResult (as defined in schemas.py)
  ```

  **4c. File Upload Endpoint**
  ```
  POST /api/parse-file
  Body: multipart/form-data with file attachment
  Response: ParseResult
  ```

  **4d. Error Handling**
  - Return clear error messages for:
    - Empty input
    - Unparseable content
    - File too large (set reasonable limit, e.g., 10 MB)

- [ ] Implement `schemas.py` with Pydantic models (as outlined in `02_architecture.md`)
- [ ] Write API tests (`tests/test_api.py`)

---

### Step 5: Build the Frontend
**Estimated time: ~3-4 hours**

- [ ] Create `index.html` — the main page structure:

  **5a. Input Panel (Top Section)**
  - Large textarea for pasting raw FIX messages
  - File upload button (styled file input) for `.txt` / `.log` files
  - Action buttons:
    - **Parse**: Send text to `/api/parse` endpoint
    - **Clear**: Reset all panels
    - **Sample**: Load a sample FIX message for demo purposes
  - Optional: delimiter selector dropdown (auto-detect by default)

  **5b. Timeline Panel (Bottom-Left)**
  - Table showing all parsed messages at a glance:
    - `#` (message index)
    - `Time` (from SendingTime tag 52)
    - `Sender` (from SenderCompID tag 49)
    - `Target` (from TargetCompID tag 56)
    - `Message Type` (from MsgType tag 35, with description)
    - `Client Order ID` (from ClOrdID tag 11)
    - `Summary` (key details like Side + Qty + Symbol)
  - Click on a row to display its details in the Detail Panel
  - Color-code rows by message type (e.g., green for New Order, red for Reject)

  **5c. Detail Panel (Bottom-Right)**
  - Shows all fields of the selected message in a table:
    - `Tag` (number)
    - `Tag Description` (name)
    - `Value` (raw value)
    - `Value Description` (human-readable, if available)
  - Highlight important fields (header, body, trailer sections)
  - "Skip common fields" checkbox to filter out BeginString, BodyLength, CheckSum

- [ ] Create `style.css`:
  - Dark theme (preferred for trading terminal aesthetics)
  - Responsive layout using CSS Grid
  - Styled table with hover effects
  - Color coding for message types
  - Professional, modern look

- [ ] Create `app.js`:
  - `parseText()` — send textarea content to API, render results
  - `parseFile()` — read file, send to API, render results
  - `renderTimeline(messages)` — populate Timeline table
  - `renderDetail(message)` — populate Detail table for selected message
  - `loadSample()` — insert sample FIX message into textarea
  - `clearAll()` — reset everything
  - Event listeners for row selection, button clicks, keyboard shortcuts

---

### Step 6: Integration Testing & Polish
**Estimated time: ~1-2 hours**

- [ ] End-to-end test with various real-world FIX message formats:
  - Single message (different versions: 4.2, 4.4)
  - Multi-message log file
  - Messages with different delimiters
  - Large log files (1000+ messages)
- [ ] Test edge cases:
  - Empty file upload
  - Non-FIX text content
  - Binary/corrupted files
  - Missing required tags
- [ ] UI polish:
  - Loading spinner during parsing
  - Error toast/notification for parse failures
  - Smooth scrolling and animations
  - Keyboard navigation support
- [ ] Cross-browser testing (Chrome, Firefox, Edge)

---

### Step 7: Documentation
**Estimated time: ~30 minutes**

- [ ] Write comprehensive `README.md`:
  - Project description
  - Setup instructions (venv, pip install, run)
  - Usage guide with screenshots
  - API documentation
  - Contributing guidelines
- [ ] Add inline code documentation (docstrings, type hints)

---

## Summary — Implementation Order

```
Step 1 → Step 2 → Step 3 → Step 4 → Step 5 → Step 6 → Step 7
Setup    Dict     Parser    API      Frontend  Testing   Docs
```

**Estimated total time: ~8-12 hours**

---

## Dependencies Summary

```
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
python-multipart>=0.0.6
pydantic>=2.0
pytest>=7.0             # dev dependency
httpx>=0.25.0           # dev dependency (for testing FastAPI)
```
