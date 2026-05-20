# Tariff Bot v2 — Architecture Reference

## Overview

A conversational Telegram bot for assigning tariffs to seats in the backoffice. The user describes pricing rules in natural language; an AI agent collects all parameters; a deterministic code pipeline generates and executes the plan — with mandatory human approval before any writes happen.

---

## Workflow Map (10 workflows total)

### Tool Sub-Workflows (independently testable)
Each accepts `api_key`, `base_url`, and specific params. Returns clean normalized output. No data table access — pure API wrappers.

| File | Purpose | Key inputs | Key outputs |
|---|---|---|---|
| `Tool — Get Session.json` | Fetch session metadata | `session_id` | `session` object |
| `Tool — Get Sectors.json` | List sectors for a hall | `hall_version_id` | `sectors[]` |
| `Tool — Get Sector Seats.json` | Get all seats in a sector | `sector_id`, `session_id` | `seats[]` with `row`, `num`, `tariff_id` |
| `Tool — Get Tariffs.json` | List tariffs for a session | `session_id` | `tariffs[]` with prices |
| `Tool — Create Tariff.json` | Create a new tariff | `payload` (full CreateTariffReq) | `created_tariff_id` |
| `Tool — Assign Tariff to Seats.json` | Assign tariff to up to 300 seats | `session_id`, `tariff_id`, `seat_ids[]` | `assigned_count` |

### Core Workflows

| File | Purpose |
|---|---|
| `Main — Router.json` | Telegram webhook entry point. Routes by phase. |
| `Core — Conversation Handler.json` | AI agent. Collects parameters, updates state. |
| `Core — Plan Generator.json` | Deterministic. Fetches live data, builds plan JSON, renders Telegram preview. |
| `Core — Approval Handler.json` | Parses user response (approve vs. feedback). |
| `Core — Executor.json` | Deterministic. Creates tariffs, assigns seats, resets state. |

---

## Data Tables (create these in n8n)

### `bot_sessions`
One row per Telegram chat_id.

| Column | Type | Description |
|---|---|---|
| `chat_id` | string | Telegram chat ID (lookup key) |
| `phase` | string | `idle` / `gathering` / `plan_generation` / `plan_review` / `executing` |
| `locked` | boolean | Prevents race conditions during async processing |
| `api_key` | string | API key for this user |
| `base_url` | string | API base URL (e.g. `https://api-gateway.dev.frhc.one`) |
| `state_json` | text | JSON — all gathered parameters (see State Schema below) |
| `plan_json` | text | JSON — the generated execution plan |
| `last_error` | text | Last error message for debugging |

### `chat_history`
Stores recent messages per chat. Cleared after successful execution.

| Column | Type | Description |
|---|---|---|
| `chat_id` | string | Telegram chat ID |
| `role` | string | `user` or `assistant` |
| `text` | text | Message content |
| `timestamp` | string | ISO timestamp |

> **Storage management:** Only last 15 rows per chat_id are loaded into AI context. All rows for a chat_id are deleted after successful execution (in the Executor). Max ~15 rows per active user at any time.

---

## State Schema (`state_json`)

```json
{
  "session_id": 12345,
  "event_id": 1,
  "venue_id": 2,
  "hall_version_id": 3,
  "event_name": "Dimash Concert",
  "venue_name": "Barys Arena",
  "hall_name": "Main Hall",
  "timezone": "Asia/Almaty",
  "currency": "KZT",
  "rules": [
    {
      "rule_id": "r1",
      "sector_id": 10,
      "sector_name": "Партер",
      "rows_from": 1,
      "rows_to": 7,
      "seats_from": null,
      "seats_to": null,
      "prices": {
        "standard": 5000,
        "child": null,
        "student": null,
        "senior": null
      }
    }
  ]
}
```

---

## Plan Schema (`plan_json`)

```json
{
  "status": "ready",
  "session_id": 12345,
  "event_name": "...",
  "venue_name": "...",
  "hall_name": "...",
  "tariffs_to_create": [
    {
      "price_key": "5000_0_0_0",
      "prices": { "standard": 5000 },
      "create_payload": { ... }
    }
  ],
  "tariffs_matched": [
    {
      "price_key": "2000_0_0_0",
      "tariff_id": 891,
      "tariff_name": "Стандарт",
      "prices": { "standard": 2000 }
    }
  ],
  "assignments": [
    {
      "sector_id": 10,
      "sector_name": "Партер",
      "rule_id": "r1",
      "price_key": "5000_0_0_0",
      "tariff_source": "new",
      "tariff_id": null,
      "seat_ids": [1001, 1002, ...],
      "seat_count": 42,
      "rows_label": "ряды 1-7",
      "prices": { "standard": 5000 }
    }
  ],
  "summary": {
    "total_seats": 178,
    "new_tariffs": 2,
    "existing_tariffs": 1,
    "sectors_affected": 2
  },
  "errors": [],
  "warnings": []
}
```

---

## Conversation Flow

```
User message
     │
     ▼
[Router] ─── /reset or /status ──► handled directly
     │
     ├── phase: idle / gathering ──► [Conversation Handler]
     │                                      │
     │                              AI collects params
     │                              AI calls update_state tool
     │                              AI calls request_plan_generation
     │                                      │
     │                               [Plan Generator]
     │                              fetches live API data
     │                              builds plan_json deterministically
     │                              renders Telegram preview message
     │                                      │
     ├── phase: plan_review ──────► [Approval Handler]
     │                                      │
     │                         ┌────────────┴────────────┐
     │                      "ОК"                    feedback text
     │                         │                         │
     │                   [Executor]           [Conversation Handler]
     │                  creates tariffs        updates rules, re-plans
     │                  assigns seats
     │                  resets state to idle
     │                  clears chat_history
     │
     └── phase: executing ──────► "⏳ подождите" message
```

---

## n8n Node Versions (verified)

These are the correct typeVersions confirmed from real n8n exports — do not downgrade:

| Node | typeVersion |
|---|---|
| `n8n-nodes-base.dataTable` | `1` |
| `n8n-nodes-base.switch` | `3.4` |
| `n8n-nodes-base.executeWorkflow` | `1.3` |

DataTable and ExecuteWorkflow nodes require a `schema` array that is auto-populated by n8n when you select the table/workflow in the UI. These cannot be fabricated from scratch — always configure in UI first, then export.

---

## Setup Checklist

After importing all 10 workflows into n8n:

1. **Create data tables** — `bot_sessions` and `chat_history` with columns listed above

2. **Table IDs in Main Router are already set** — `bot_sessions` and `chat_history` IDs are populated in `Main — Router.json`. Other workflows that need DataTable access (e.g. Executor) will need their own DataTable nodes configured via the n8n UI.

3. **Replace workflow IDs** — in `Main — Router.json`, search for these two placeholder strings and replace with real imported workflow IDs:
   - `REPLACE_CONVERSATION_HANDLER_ID`
   - `REPLACE_APPROVAL_HANDLER_ID`
   Also update `cachedResultUrl` and `cachedResultName` to match.
   Do the same for any Execute Workflow nodes in other core workflows.

4. **Set Telegram credentials** — add your bot token to each Telegram node (`"id": "REPLACE"`)

5. **Set Anthropic credentials** — add API key to the Claude Sonnet node in Conversation Handler

6. **Add first user row** to `bot_sessions` with `chat_id`, `api_key`, and `base_url` for each authorized user

7. **Activate** `Main — Router` workflow (it is the only one with a Telegram trigger)

---

## Testing Strategy

### Stage 1 — Conversation + Plan Generation (no code changes needed)
Run the bot normally but never send "ОК" to approve the plan. This tests:
- Telegram message intake and routing
- AI conversation and parameter gathering
- Plan generation and Telegram preview

The Executor never fires, so no real data is touched.

### Stage 2 — Full loop with stub Executor
Replace the Executor with a stub that skips Create Tariff and Assign Tariff, resets state to `idle`, and sends a success message. Tests the approval → execution → reset loop end-to-end without touching real data.

### Tool workflow testing (independent)

Each tool workflow can be tested via n8n's manual trigger:

```
Tool — Get Session        → pass: api_key, base_url, session_id=12345
Tool — Get Sectors        → pass: api_key, base_url, hall_version_id=456
Tool — Get Sector Seats   → pass: api_key, base_url, sector_id=789, session_id=12345
Tool — Get Tariffs        → pass: api_key, base_url, session_id=12345
Tool — Create Tariff      → pass: api_key, base_url, payload={...}
Tool — Assign Tariff      → pass: api_key, base_url, session_id, tariff_id, seat_ids=[1,2,3]
```

---

## Bot Commands

| Command | Behavior |
|---|---|
| `/start` | Reset state, greeting message |
| `/reset` | Clear state_json, plan_json, set phase to idle |
| `/status` | Show current phase, session_id, rule count |

---

## Auth

All API calls send a `Cookie` header with value `session_id=<token>`.

```
Cookie: session_id=abc123xyz...
```

The token is stored in the `api_key` column of the `bot_sessions` table (the column name is kept generic for simplicity). It is passed to each tool workflow as `api_key` and injected into the HTTP request header at call time.

> **Note:** This is cookie-based session auth, not a stateless API key. If the session token expires, API calls will return 401/403. The bot will surface this as an error on the next operation — the user will need to update their token in the `bot_sessions` table.

---

## What's NOT in MVP (future additions)

- File/attachment reading (layout rules from Excel/PDF)
- Editing existing tariffs (only create + assign)
- Inline keyboard buttons for approval (currently text-based)
- Multi-session batch operations
- Audit log of past executions
