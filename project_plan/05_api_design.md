# FIX AI — API Design

## Base URL

```
http://localhost:8000
```

---

## Endpoints

### 1. Serve Frontend

```
GET /
```
Serves the main `index.html` page.

---

### 2. Parse FIX Text

```
POST /api/parse
Content-Type: application/json
```

**Request Body:**

```json
{
  "raw_text": "8=FIX.4.2\u00019=178\u000135=D\u000149=SENDER\u000156=TARGET\u0001...",
  "delimiter": null,
  "skip_heartbeats": false,
  "skip_common_fields": false
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `raw_text` | string | ✅ | Raw FIX message(s) text |
| `delimiter` | string \| null | ❌ | Delimiter character; `null` for auto-detect |
| `skip_heartbeats` | boolean | ❌ | Filter out Heartbeat messages (MsgType=0). Default: `false` |
| `skip_common_fields` | boolean | ❌ | Omit BeginString(8), BodyLength(9), CheckSum(10) from detail. Default: `false` |

**Success Response:** `200 OK`

```json
{
  "message_count": 2,
  "messages": [
    {
      "message_index": 0,
      "fix_version": "FIX.4.2",
      "msg_type": "D",
      "msg_type_description": "New Order - Single",
      "sender": "SENDER_COMP",
      "target": "TARGET_COMP",
      "timestamp": "20231010-12:30:00",
      "client_order_id": "ORDER123",
      "summary": "Buy 100 AAPL @ 150.50 Limit",
      "fields": [
        {
          "tag": 8,
          "tag_description": "BeginString",
          "value": "FIX.4.2",
          "value_description": null
        },
        {
          "tag": 35,
          "tag_description": "MsgType",
          "value": "D",
          "value_description": "New Order - Single"
        },
        {
          "tag": 54,
          "tag_description": "Side",
          "value": "1",
          "value_description": "Buy"
        }
      ]
    }
  ]
}
```

**Error Response:** `400 Bad Request`

```json
{
  "detail": "No valid FIX messages found in input"
}
```

---

### 3. Parse FIX File

```
POST /api/parse-file
Content-Type: multipart/form-data
```

**Request Body:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `file` | file | ✅ | Text file (.txt, .log, .fix) containing FIX messages |
| `skip_heartbeats` | boolean | ❌ | Default: `false` |
| `skip_common_fields` | boolean | ❌ | Default: `false` |

**Success Response:** Same as `/api/parse` — `200 OK` with `ParseResult` JSON.

**Error Responses:**

| Code | Condition |
|------|-----------|
| `400` | Empty file or no valid FIX messages |
| `413` | File exceeds 10 MB size limit |
| `415` | Unsupported file type |

---

### 4. Health Check

```
GET /api/health
```

**Response:** `200 OK`

```json
{
  "status": "ok",
  "version": "0.1.0",
  "fix_versions_loaded": ["FIX.4.0", "FIX.4.2", "FIX.4.4", "FIX.5.0"]
}
```

---

## Error Handling

All errors follow a consistent format:

```json
{
  "detail": "Human-readable error message"
}
```

| HTTP Code | Meaning |
|-----------|---------|
| `200` | Success |
| `400` | Bad request (invalid input, no FIX messages found) |
| `413` | File too large |
| `415` | Unsupported media type |
| `422` | Validation error (Pydantic) |
| `500` | Internal server error |
