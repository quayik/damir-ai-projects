# CLAUDE.md — n8n DataTable Node: Verified Findings

_Source of truth: real workflows exported by Damir (`My workflow 6.json`, `My workflow 6 (1).json`). Do NOT rely on guessed/generated DataTable node JSON — always use these as reference._

---

## ✅ All valid operations

| Operation | `operation` field value | Purpose |
|---|---|---|
| Insert | _(no `operation` field)_ | Always inserts a new row |
| Update | `"update"` | Updates rows matching filter |
| Upsert | `"upsert"` | Insert if no match, update if match found |
| Get | `"get"` | Fetch rows matching filter |
| Row Exists | `"rowExists"` | Check if a row exists |
| Delete | `"deleteRows"` | Delete rows matching filter |

## ❌ Operations that DO NOT exist
- `"create"` — **does not exist. Never use it.**
- `"delete"` — the real operation name is `"deleteRows"`

---

## dataTableId — correct format (all operations)

```json
"dataTableId": {
  "__rl": true,
  "value": "4ehGMmYVXVBAb59L",
  "mode": "list",
  "cachedResultName": "bot_sessions",
  "cachedResultUrl": "/projects/4BOWKJZxZYscoIAp/datatables/4ehGMmYVXVBAb59L"
}
```

**Critical rules:**
- `mode` must be `"list"` — NEVER `"id"`
- `value` is the real table ID string — NEVER an expression like `={{ ... }}`
- `cachedResultName` is the human-readable table name
- `cachedResultUrl` is the internal n8n path
- **These IDs can only come from the user's n8n instance — they cannot be guessed or generated**

---

## Real table IDs (Damir's n8n instance)

| Table | ID | cachedResultUrl |
|---|---|---|
| `bot_sessions` | `4ehGMmYVXVBAb59L` | `/projects/4BOWKJZxZYscoIAp/datatables/4ehGMmYVXVBAb59L` |
| `chat_history` | `GZ9ksNrOZgFuLPGH` | `/projects/4BOWKJZxZYscoIAp/datatables/GZ9ksNrOZgFuLPGH` |

---

## Insert — correct structure (no `operation` field)

The insert operation is the **default** — there is no `operation` field at all.

```json
{
  "parameters": {
    "dataTableId": { "__rl": true, "value": "GZ9ksNrOZgFuLPGH", "mode": "list", "cachedResultName": "chat_history", "cachedResultUrl": "/projects/4BOWKJZxZYscoIAp/datatables/GZ9ksNrOZgFuLPGH" },
    "columns": {
      "mappingMode": "defineBelow",
      "value": {
        "chat_id": "={{ $json.chat_id }}",
        "role": "user",
        "text": "={{ $json.text }}",
        "timestamp": "={{ $json.timestamp }}"
      },
      "matchingColumns": [],
      "schema": [
        { "id": "chat_id",   "displayName": "chat_id",   "required": false, "defaultMatch": false, "display": true, "type": "string", "readOnly": false, "removed": false },
        { "id": "role",      "displayName": "role",      "required": false, "defaultMatch": false, "display": true, "type": "string", "readOnly": false, "removed": false },
        { "id": "text",      "displayName": "text",      "required": false, "defaultMatch": false, "display": true, "type": "string", "readOnly": false, "removed": false },
        { "id": "timestamp", "displayName": "timestamp", "required": false, "defaultMatch": false, "display": true, "type": "string", "readOnly": false, "removed": false }
      ],
      "attemptToConvertTypes": false,
      "convertFieldsToString": false
    },
    "options": {}
  },
  "type": "n8n-nodes-base.dataTable",
  "typeVersion": 1
}
```

**No `filters` field.** No `operation` field. This always creates a new row — use this for append-only writes like chat_history.

---

## `update` — correct structure

```json
{
  "parameters": {
    "operation": "update",
    "dataTableId": { "__rl": true, "value": "4ehGMmYVXVBAb59L", "mode": "list", "cachedResultName": "bot_sessions", "cachedResultUrl": "/projects/4BOWKJZxZYscoIAp/datatables/4ehGMmYVXVBAb59L" },
    "filters": {
      "conditions": [
        { "keyName": "chat_id", "keyValue": "={{ $json.chat_id }}" }
      ]
    },
    "columns": {
      "mappingMode": "defineBelow",
      "value": {
        "phase": "idle",
        "locked": false,
        "state_json": "{}",
        "plan_json": "{}",
        "last_error": ""
      },
      "matchingColumns": [],
      "schema": [
        { "id": "chat_id",    "displayName": "chat_id",    "required": false, "defaultMatch": false, "display": true, "type": "string",  "readOnly": false, "removed": false },
        { "id": "phase",      "displayName": "phase",      "required": false, "defaultMatch": false, "display": true, "type": "string",  "readOnly": false, "removed": false },
        { "id": "locked",     "displayName": "locked",     "required": false, "defaultMatch": false, "display": true, "type": "boolean", "readOnly": false, "removed": false },
        { "id": "api_key",    "displayName": "api_key",    "required": false, "defaultMatch": false, "display": true, "type": "string",  "readOnly": false, "removed": false },
        { "id": "base_url",   "displayName": "base_url",   "required": false, "defaultMatch": false, "display": true, "type": "string",  "readOnly": false, "removed": false },
        { "id": "state_json", "displayName": "state_json", "required": false, "defaultMatch": false, "display": true, "type": "string",  "readOnly": false, "removed": false },
        { "id": "plan_json",  "displayName": "plan_json",  "required": false, "defaultMatch": false, "display": true, "type": "string",  "readOnly": false, "removed": false },
        { "id": "last_error", "displayName": "last_error", "required": false, "defaultMatch": false, "display": true, "type": "string",  "readOnly": false, "removed": false }
      ],
      "attemptToConvertTypes": false,
      "convertFieldsToString": false
    },
    "options": {}
  },
  "type": "n8n-nodes-base.dataTable",
  "typeVersion": 1
}
```

**`locked` column type is `"boolean"` in the schema** — not `"string"`. Its value should be `true`/`false` (not `"true"`/`"false"`).

---

## `upsert` — correct structure

```json
{
  "parameters": {
    "operation": "upsert",
    "dataTableId": { "__rl": true, "value": "TABLE_ID", "mode": "list", "cachedResultName": "TABLE_NAME", "cachedResultUrl": "/projects/PROJECT_ID/datatables/TABLE_ID" },
    "filters": {
      "conditions": [
        { "keyName": "chat_id", "keyValue": "={{ $json.chat_id }}" }
      ]
    },
    "columns": {
      "mappingMode": "defineBelow",
      "value": { ... },
      "matchingColumns": [],
      "schema": [ ... ],
      "attemptToConvertTypes": false,
      "convertFieldsToString": false
    },
    "options": {}
  },
  "type": "n8n-nodes-base.dataTable",
  "typeVersion": 1
}
```

`filters` = the match condition. If match found → update. If not found → insert.

---

## `get` — correct structure

```json
{
  "parameters": {
    "operation": "get",
    "dataTableId": { "__rl": true, "value": "TABLE_ID", "mode": "list", "cachedResultName": "TABLE_NAME", "cachedResultUrl": "/projects/PROJECT_ID/datatables/TABLE_ID" },
    "filters": {
      "conditions": [
        { "keyName": "chat_id", "keyValue": "={{ $json.chat_id }}" }
      ]
    }
  },
  "type": "n8n-nodes-base.dataTable",
  "typeVersion": 1
}
```

No `columns`, no `schema`, no `options`.

---

## `rowExists` — correct structure

```json
{
  "parameters": {
    "operation": "rowExists",
    "dataTableId": { "__rl": true, "value": "TABLE_ID", "mode": "list", "cachedResultName": "TABLE_NAME", "cachedResultUrl": "/projects/PROJECT_ID/datatables/TABLE_ID" },
    "filters": {
      "conditions": [
        { "keyName": "chat_id", "keyValue": "={{ $json.chat_id }}" }
      ]
    }
  },
  "type": "n8n-nodes-base.dataTable",
  "typeVersion": 1
}
```

Same shape as `get` — just filters, no columns.

---

## `deleteRows` — correct structure

```json
{
  "parameters": {
    "operation": "deleteRows",
    "dataTableId": { "__rl": true, "value": "TABLE_ID", "mode": "list", "cachedResultName": "TABLE_NAME", "cachedResultUrl": "/projects/PROJECT_ID/datatables/TABLE_ID" },
    "filters": {
      "conditions": [
        { "keyName": "chat_id", "keyValue": "={{ $json.chat_id }}" }
      ]
    },
    "options": {}
  },
  "type": "n8n-nodes-base.dataTable",
  "typeVersion": 1
}
```

---

## Key rules

1. **`schema` array is mandatory** for `insert`, `update`, and `upsert`. It is auto-populated by n8n when you select the table in the UI. It cannot be fabricated — each column must be listed with real metadata including the correct `type` (`"string"`, `"boolean"`, etc.).

2. **I cannot generate DataTable nodes from scratch.** Damir must add DataTable nodes manually in the n8n UI, then export and share the JSON for me to use as a base.

3. **For append-only inserts** (e.g. chat_history) — use the default insert operation (no `operation` field). Do NOT use `upsert` with a never-matching filter.

4. **`filters.conditions`** always use `keyName` / `keyValue` — NOT `leftValue` / `rightValue` (that's the IF node format).

5. **`locked` is a boolean column** — pass `true`/`false`, not `"true"`/`"false"`.

---

## Switch node — correct structure (typeVersion 3.4)

Each route is a **condition**, not a simple value match. `typeVersion` must be `3.4`.

```json
{
  "parameters": {
    "rules": {
      "values": [
        {
          "conditions": {
            "options": { "caseSensitive": true, "leftValue": "", "typeValidation": "strict", "version": 3 },
            "conditions": [
              {
                "id": "UNIQUE-UUID-HERE",
                "leftValue": "={{ $json.route }}",
                "rightValue": "conversation",
                "operator": { "type": "string", "operation": "equals", "name": "filter.operator.equals" }
              }
            ],
            "combinator": "and"
          },
          "renameOutput": true,
          "outputKey": "conversation"
        }
      ]
    },
    "options": {}
  },
  "type": "n8n-nodes-base.switch",
  "typeVersion": 3.4
}
```

**Key differences from old format (typeVersion 3.2):**
- No `dataType` or `value` fields at the top level
- Each rule has a full `conditions` block (same format as IF node) — not just `outputIndex` + `value`
- `renameOutput: true` + `outputKey` labels the output pin by name
- `typeVersion` must be `3.4`, not `3.2`

---

## Execute Workflow node — correct structure (typeVersion 1.3)

```json
{
  "parameters": {
    "workflowId": {
      "__rl": true,
      "value": "kaca8eSyMQNfF5ZL",
      "mode": "list",
      "cachedResultUrl": "/workflow/kaca8eSyMQNfF5ZL",
      "cachedResultName": "v2 Tool — Get Session"
    },
    "workflowInputs": {
      "mappingMode": "defineBelow",
      "value": {
        "api_key": "={{ $json.api_key }}",
        "base_url": "={{ $json.base_url }}",
        "session_id": "={{ $json.session_id }}"
      },
      "matchingColumns": [],
      "schema": [
        { "id": "api_key",    "displayName": "api_key",    "required": false, "defaultMatch": false, "display": true, "canBeUsedToMatch": true, "type": "string", "removed": false },
        { "id": "base_url",   "displayName": "base_url",   "required": false, "defaultMatch": false, "display": true, "canBeUsedToMatch": true, "type": "string", "removed": false },
        { "id": "session_id", "displayName": "session_id", "required": false, "defaultMatch": false, "display": true, "canBeUsedToMatch": true, "type": "number", "removed": false }
      ],
      "attemptToConvertTypes": false,
      "convertFieldsToString": true
    },
    "options": {}
  },
  "type": "n8n-nodes-base.executeWorkflow",
  "typeVersion": 1.3
}
```

**Key differences from old format (typeVersion 1.2):**
- `typeVersion`: `1.2` → `1.3`
- `workflowId`: `mode: "id"` → `mode: "list"` with `cachedResultUrl` and `cachedResultName`
- Input params: `fields.values[]` → `workflowInputs` with `schema` (similar to DataTable)
- Schema entries have `canBeUsedToMatch: true` (DataTable schema does NOT have this field)
- `convertFieldsToString: true` (DataTable uses `false`)
- The schema is auto-populated by n8n UI when you select the target workflow — workflow IDs cannot be guessed

---

## LangChain toolCode node — correct typeVersion

Verified from `My workflow 6 (3).json` (real export from Damir's n8n instance).

```json
{
  "parameters": {
    "name": "my_tool",
    "description": "What this tool does",
    "jsCode": "// tool logic here\nreturn JSON.stringify({ ok: true });"
  },
  "type": "@n8n/n8n-nodes-langchain.toolCode",
  "typeVersion": 1.3
}
```

**Critical rule: `typeVersion` must be `1.3` — NOT `2`.** Version 2 is not installed in Damir's n8n instance and will show "Install this node to use it" error.

`$fromAI('param_name', 'description', 'type')` works inside `jsCode` at typeVersion 1.3.

---

## LangChain toolWorkflow node — correct structure (typeVersion 2.2)

Verified from `My workflow 6 (4).json` (real export from Damir's n8n instance).

```json
{
  "parameters": {
    "workflowId": {
      "__rl": true,
      "value": "kaca8eSyMQNfF5ZL",
      "mode": "list",
      "cachedResultUrl": "/workflow/kaca8eSyMQNfF5ZL",
      "cachedResultName": "v2 Tool — Get Session"
    },
    "workflowInputs": {
      "mappingMode": "defineBelow",
      "value": {
        "api_key": "={{ $('Build AI Prompt').first().json.api_key }}",
        "base_url": "={{ $('Build AI Prompt').first().json.base_url }}",
        "session_id": "={{ $fromAI('session_id', 'The session ID to fetch', 'number') }}"
      },
      "matchingColumns": [],
      "schema": [
        { "id": "api_key",    "displayName": "api_key",    "required": false, "defaultMatch": false, "display": true, "canBeUsedToMatch": true, "type": "string", "removed": false },
        { "id": "base_url",   "displayName": "base_url",   "required": false, "defaultMatch": false, "display": true, "canBeUsedToMatch": true, "type": "string", "removed": false },
        { "id": "session_id", "displayName": "session_id", "required": false, "defaultMatch": false, "display": true, "canBeUsedToMatch": true, "type": "number", "removed": false }
      ],
      "attemptToConvertTypes": false,
      "convertFieldsToString": false
    }
  },
  "type": "@n8n/n8n-nodes-langchain.toolWorkflow",
  "typeVersion": 2.2
}
```

**Key rules:**
- `typeVersion` must be `2.2` — NOT `2`
- **NO `name` or `description` fields in parameters** — these break the node. The tool name shown to the AI comes from the node's display `name` field, not parameters.
- Format is `workflowInputs` + `schema` (same shape as executeWorkflow 1.3)
- `convertFieldsToString: false` — opposite of executeWorkflow which uses `true`
- `mode` must be `"list"` with real workflow ID — NEVER `"id"`
- Parameters from **node context** (e.g. `api_key`, `base_url`) → use regular n8n expressions like `$('Build AI Prompt').first().json.api_key`
- Parameters the **AI provides** (e.g. `session_id`, `hall_version_id`) → use `$fromAI('name', 'description', 'type')` expression so the AI injects the real value at runtime.

## Real workflow IDs (Damir's n8n instance)

| Workflow | ID | cachedResultUrl |
|---|---|---|
| `v2 Tool — Get Session` | `kaca8eSyMQNfF5ZL` | `/workflow/kaca8eSyMQNfF5ZL` |
| `v2 Tool — Get Sectors` | `N2KrOtxlIgBssqeu` | `/workflow/N2KrOtxlIgBssqeu` |

---

## Workflow edit rules

- **Never edit workflow JSON without Damir's explicit approval.**
- When proposing a JSON change: show the diff/proposed change first, explain the reasoning, wait for confirmation.
- When Damir shares a new workflow export: read it first to learn current structure before proposing changes.
