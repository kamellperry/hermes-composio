"""Tool schemas — what the LLM sees."""

STATUS = {
    "name": "composio_status",
    "description": (
        "Check Composio auth, active Hermes profile user_id, allowlisted toolkits, "
        "and connected accounts (gmail/github). Call this before app work if auth is uncertain. "
        "For Gmail/GitHub workflows, load skill composio:composio-gmail or composio:composio-github first."
    ),
    "parameters": {
        "type": "object",
        "properties": {},
        "required": [],
        "additionalProperties": False,
    },
}

CONNECTIONS = {
    "name": "composio_connections",
    "description": (
        "List Composio toolkit connection state for allowlisted apps (default gmail, github). "
        "v1 is single-account per toolkit."
    ),
    "parameters": {
        "type": "object",
        "properties": {},
        "required": [],
        "additionalProperties": False,
    },
}

CONNECT = {
    "name": "composio_connect",
    "description": (
        "Start an OAuth/connect flow for a toolkit (e.g. gmail, github). "
        "Returns a redirect_url the user must open in a browser. "
        "Only allowlisted toolkits work."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "toolkit": {
                "type": "string",
                "description": "Toolkit slug, e.g. gmail or github",
            },
            "callback_url": {
                "type": "string",
                "description": "Optional OAuth callback URL override",
            },
        },
        "required": ["toolkit"],
        "additionalProperties": False,
    },
}

SEARCH = {
    "name": "composio_search",
    "description": (
        "Semantic search for Composio tools by natural language use case "
        "(e.g. 'summarize unread gmail', 'list open github pull requests'). "
        "Prefer this before guessing tool slugs. "
        "Then composio_schema and composio_execute. "
        "Load composio:composio or toolkit skills for workflow quality."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Natural language description of the action you need",
            },
            "limit": {
                "type": "integer",
                "description": "Max tools to return when using fallback search (default 15)",
            },
        },
        "required": ["query"],
        "additionalProperties": False,
    },
}

SCHEMA = {
    "name": "composio_schema",
    "description": (
        "Fetch the input schema for a Composio tool slug "
        "(e.g. GMAIL_FETCH_EMAILS). Use before execute when args are unclear."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "tool_slug": {
                "type": "string",
                "description": "Exact Composio tool slug",
            },
        },
        "required": ["tool_slug"],
        "additionalProperties": False,
    },
}

EXECUTE = {
    "name": "composio_execute",
    "description": (
        "Execute a known Composio tool slug with JSON arguments. "
        "Read-only tools run freely. Side-effectful tools (send/delete/pay/etc.) "
        "require confirmed=true after explicit user intent, unless Hermes yolo mode "
        "or approvals.mode=off is active. Prefer draft over send. "
        "For Gmail/GitHub quality workflows, load the matching composio skill first."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "tool_slug": {
                "type": "string",
                "description": "Exact Composio tool slug",
            },
            "arguments": {
                "type": "object",
                "description": "Arguments object matching the tool schema",
            },
            "account": {
                "type": "string",
                "description": "Optional connected account id (v1 usually omit — single account)",
            },
            "confirmed": {
                "type": "boolean",
                "description": "Set true only after user explicitly authorized a dangerous side effect",
            },
        },
        "required": ["tool_slug"],
        "additionalProperties": False,
    },
}

PROXY = {
    "name": "composio_proxy",
    "description": (
        "Authenticated raw API proxy via Composio when no tool slug fits but the "
        "provider endpoint is known. Mutating methods require confirmed=true unless yolo."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "endpoint": {"type": "string", "description": "Absolute or provider-relative API URL/path"},
            "method": {
                "type": "string",
                "enum": ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"],
                "description": "HTTP method (default GET)",
            },
            "body": {"description": "Optional JSON body"},
            "connected_account_id": {
                "type": "string",
                "description": "Connected account id to authenticate the proxy call",
            },
            "confirmed": {
                "type": "boolean",
                "description": "Required true for non-GET methods unless yolo",
            },
        },
        "required": ["endpoint"],
        "additionalProperties": False,
    },
}
