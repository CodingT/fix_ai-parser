# FIX AI — FIX Dictionary Specification

## Overview

The FIX dictionary is the core data layer that maps numeric tags to human-readable names and enum values to their descriptions. This document specifies the dictionary file format, data sources, and supported FIX versions.

---

## Supported FIX Protocol Versions

| Version | File | Priority | Notes |
|---------|------|----------|-------|
| FIX 4.0 | `fix40.json` | Low | Legacy, rarely used |
| FIX 4.2 | `fix42.json` | **High** | Most widely used in production |
| FIX 4.4 | `fix44.json` | **High** | Common in modern deployments |
| FIX 5.0 | `fix50.json` | Medium | Newer standard, growing adoption |

---

## Dictionary JSON Schema

Each version file follows this structure:

```json
{
  "version": "FIX.4.2",
  "fields": {
    "<tag_number>": {
      "name": "<TagName>",
      "type": "<DataType>",
      "description": "<Brief description of the field>",
      "values": {
        "<value>": "<description>",
        ...
      }
    }
  },
  "message_types": {
    "<msg_type_code>": {
      "name": "<MessageTypeName>",
      "category": "<admin|app>",
      "description": "<Brief description>"
    }
  }
}
```

### Example Entries

```json
{
  "version": "FIX.4.2",
  "fields": {
    "8": {
      "name": "BeginString",
      "type": "String",
      "description": "Identifies beginning of new message and protocol version"
    },
    "35": {
      "name": "MsgType",
      "type": "String",
      "description": "Defines message type",
      "values": {
        "0": "Heartbeat",
        "1": "Test Request",
        "2": "Resend Request",
        "3": "Reject",
        "4": "Sequence Reset",
        "5": "Logout",
        "8": "Execution Report",
        "9": "Order Cancel Reject",
        "A": "Logon",
        "D": "New Order - Single",
        "F": "Order Cancel Request",
        "G": "Order Cancel/Replace Request"
      }
    },
    "39": {
      "name": "OrdStatus",
      "type": "Char",
      "description": "Identifies current status of order",
      "values": {
        "0": "New",
        "1": "Partially Filled",
        "2": "Filled",
        "4": "Canceled",
        "5": "Replaced",
        "6": "Pending Cancel",
        "8": "Rejected",
        "A": "Pending New",
        "C": "Expired"
      }
    },
    "40": {
      "name": "OrdType",
      "type": "Char",
      "description": "Order type",
      "values": {
        "1": "Market",
        "2": "Limit",
        "3": "Stop",
        "4": "Stop Limit",
        "P": "Pegged"
      }
    },
    "54": {
      "name": "Side",
      "type": "Char",
      "description": "Side of order",
      "values": {
        "1": "Buy",
        "2": "Sell",
        "3": "Buy Minus",
        "4": "Sell Plus",
        "5": "Sell Short",
        "6": "Sell Short Exempt"
      }
    }
  }
}
```

---

## Data Sources

| Source | URL | Content |
|--------|-----|---------|
| GitHub - pierrechauvin | `pierrechauvin/fix-protocol-dictionary-json` | Tag numbers, names, types (FIX 4.0–5.0) |
| GitHub Gist | FIX 4.4 tags gist | Tags with value descriptions |
| OnixS | `onixs.biz/fix-dictionary` | Comprehensive field reference |
| B2BITS | `b2bits.com/fixopaedia` | FIXopaedia - complete FIX reference |
| FIX Trading Community | `fixtrading.org` | Official FIX protocol specifications |

### Data Collection Strategy

1. Start with the GitHub JSON data for tag names and types
2. Enrich with value enum descriptions from the gist and OnixS
3. Cross-reference against B2BITS FIXopaedia for accuracy
4. Programmatically merge into the final JSON format

---

## Key Tags to Prioritize (Must Have Value Descriptions)

These tags have enumerated values that are critical for human readability:

| Tag | Name | Why |
|-----|------|-----|
| 35 | MsgType | Identifies every message type |
| 39 | OrdStatus | Order lifecycle status |
| 40 | OrdType | Market, Limit, Stop, etc. |
| 54 | Side | Buy, Sell, Short |
| 59 | TimeInForce | Day, GTC, IOC, FOK |
| 150 | ExecType | Execution report type |
| 20 | ExecTransType | Execution transaction type |
| 47 | Rule80A | Order capacity |
| 77 | PositionEffect | Open, Close |
| 87 | AllocStatus | Allocation status |
| 103 | OrdRejReason | Order reject reason code |
| 127 | DKReason | Don't Know reason |
| 150 | ExecType | Execution type |
| 373 | SessionRejectReason | Session-level reject reason |
| 434 | CxlRejResponseTo | Cancel reject linked to |
| 442 | MultiLegReportingType | Multi-leg reporting |

---

## Dictionary Lookup Behavior

```
Input:  tag=54, value="1", version="FIX.4.2"
Output: { tag_name: "Side", value_description: "Buy" }

Input:  tag=55, value="AAPL", version="FIX.4.2"
Output: { tag_name: "Symbol", value_description: null }
         (no enum — value is the literal symbol)

Input:  tag=9999, value="foo", version="FIX.4.2"
Output: { tag_name: "Unknown (9999)", value_description: null }
         (unknown tag — gracefully handled)
```
