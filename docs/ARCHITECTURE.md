# Architecture

Hermes Composio plugin = thin meta-tool runtime + plugin-bundled Codex-style skills + keyword router.

## Runtime tools

composio_status, composio_connections, composio_connect, composio_search, composio_schema, composio_execute, composio_proxy

## Why meta-tools

Hermes prompt-caches tool schemas. Registering hundreds of Composio actions would be expensive and brittle. Skills teach workflows; tools stay stable.

## Identity

`resolve_user_id()` → default `hermes-<profile>` for multi-profile isolation while remaining single-human product-wise.

## Discovery

Plugin skills are not global-indexed. `pre_llm_call` keyword router injects short load hints.

## Safety

Dangerous executes require `confirmed=true` unless Hermes yolo / approvals.mode=off.
