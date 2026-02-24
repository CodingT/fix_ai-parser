# FIX AI — UI Design & Wireframe

## Layout Overview

The UI follows a three-panel layout inspired by the reference site, with a dark trading-terminal aesthetic.

```
┌─────────────────────────────────────────────────────────────────────┐
│  🔧 FIX AI — Message Parser & Analyzer                    [v0.1]  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    INPUT PANEL                               │   │
│  │                                                              │   │
│  │  [Paste FIX messages here...]                                │   │
│  │  8=FIX.4.2|9=178|35=D|49=SENDER|56=TARGET|...               │   │
│  │                                                              │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  [📋 Parse]  [🗑️ Clear]  [📎 Upload File]  [📄 Sample]           │
│                                                                     │
├────────────────────────────────┬────────────────────────────────────┤
│        TIMELINE PANEL          │          DETAIL PANEL              │
│                                │                                    │
│  # │ Time  │ Sender │ Message  │  Tag │ Description │ Value  │ Desc│
│  ──┼───────┼────────┼────────  │  ────┼─────────────┼────────┼─────│
│  1 │ 12:30 │ SENDER │ NewOrder │   8  │ BeginString │ FIX4.2 │     │
│ >2 │ 12:31 │ TARGET │ ExecRpt  │  35  │ MsgType     │ D      │ New │
│  3 │ 12:32 │ SENDER │ Cancel   │  49  │ SenderComp  │ SENDER │     │
│    │       │        │          │  54  │ Side        │ 1      │ Buy │
│    │       │        │          │  55  │ Symbol      │ AAPL   │     │
│    │       │        │          │  38  │ OrderQty    │ 100    │     │
│    │       │        │          │  44  │ Price       │ 150.50 │     │
│    │       │        │          │  40  │ OrdType     │ 2      │ Lmt │
│    │       │        │          │  10  │ CheckSum    │ 128    │     │
└────────────────────────────────┴────────────────────────────────────┘
```

---

## Panel Specifications

### 1. Header Bar

- Application name: **FIX AI** with a subtle icon/logo
- Version indicator
- Dark background with accent color (teal/cyan gradient)

### 2. Input Panel

| Element | Details |
|---------|---------|
| **Textarea** | Multi-line, monospace font, ~5 rows default, auto-expandable |
| **Placeholder** | "Paste raw FIX messages here... (supports SOH, pipe, and caret delimiters)" |
| **File Upload** | Styled button, accepts `.txt`, `.log`, `.fix` files |
| **Parse Button** | Primary action, prominent styling (accent color) |
| **Clear Button** | Secondary, resets all panels |
| **Sample Button** | Loads a pre-built multi-message FIX log sample |

### 3. Timeline Panel (Bottom-Left, ~40% width)

| Column | Source Tag | Description |
|--------|-----------|-------------|
| `#` | (index) | Message sequence number |
| `Time` | Tag 52 (SendingTime) | Formatted timestamp |
| `Sender` | Tag 49 (SenderCompID) | Sending entity |
| `Target` | Tag 56 (TargetCompID) | Receiving entity |
| `Type` | Tag 35 (MsgType) | Message type with description |
| `Summary` | Computed | Key details (e.g., "Buy 100 AAPL @ 150.50") |

**Interactions:**
- Click a row → populate Detail Panel with that message's fields
- Selected row highlighted with accent color
- Color-coded badges for message types:
  - 🟢 Green: New orders, Logon
  - 🔵 Blue: Execution Reports
  - 🟡 Yellow: Cancel/Replace requests
  - 🔴 Red: Rejects, Logout
  - ⚪ Gray: Heartbeats, Admin

### 4. Detail Panel (Bottom-Right, ~60% width)

| Column | Description |
|--------|-------------|
| `Tag` | Numeric tag number |
| `Tag Description` | Human-readable field name |
| `Value` | Raw value from the message |
| `Value Description` | Human-readable meaning (for enumerated fields) |

**Features:**
- "Skip common fields" toggle (hides tags 8, 9, 10)
- Field rows color-coded by section:
  - Header fields (8, 9, 35, 49, 56, etc.) — subtle highlight
  - Body fields — default
  - Trailer fields (10) — subtle highlight
- Copy value on click
- Search/filter within detail fields

---

## Visual Design Principles

### Color Palette (Dark Theme)

| Role | Color | Hex |
|------|-------|-----|
| Background | Dark Navy | `#0d1117` |
| Surface | Dark Slate | `#161b22` |
| Card/Panel | Charcoal | `#1c2333` |
| Border | Subtle Gray | `#30363d` |
| Primary Text | White | `#e6edf3` |
| Secondary Text | Gray | `#8b949e` |
| Accent | Teal/Cyan | `#58a6ff` |
| Success | Green | `#3fb950` |
| Warning | Yellow | `#d29922` |
| Error/Reject | Red | `#f85149` |
| Info | Blue | `#58a6ff` |

### Typography

- **Font**: `'JetBrains Mono'` or `'Fira Code'` for data/code (monospace)
- **UI Font**: `'Inter'` or `'Segoe UI'` for labels and headers
- **Sizes**: 14px body, 12px table cells, 18px section headers

### Micro-interactions

- Hover effects on table rows (subtle background change)
- Smooth transitions when selecting timeline rows
- Loading spinner/pulse animation during API calls
- Fade-in for parsed results
- Toast notifications for errors (slide in from top-right)

---

## Responsive Behavior

| Viewport | Layout |
|----------|--------|
| Desktop (>1200px) | Full three-panel layout as shown above |
| Tablet (768-1200px) | Timeline and Detail stack vertically below input |
| Mobile (<768px) | All panels stack vertically, full width |

---

## Future UI Enhancements (Phase 2 - AI)

- **AI Analysis Button**: Send parsed messages to AI for analysis
- **AI Insights Panel**: Display AI-generated observations, warnings, and explanations
- **Message Flow Diagram**: Visual sequence diagram of message exchange
- **Search & Filter**: Global search across all messages and fields
- **Export**: Download parsed results as CSV or JSON
