# Composio Hermes Plugin / Tools / Skills Surface — Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task after Kamell approves execution.
> **Status:** plan only. Do not implement plugin code until explicitly authorized.

**Goal:** Build a standalone Hermes Composio integration that gives Hermes Codex-quality connector workflows: a thin stable tool runtime plus progressive-disclosure skills modeled on OpenAI’s curated plugin skills (Gmail/GitHub), without flooding the model tool schema with every Composio action.

**Architecture:** One standalone Hermes plugin (`composio`) owns auth, connection state, and a small set of meta-tools over the Composio SDK. Toolkit-specific quality lives in Codex-style skill packs (umbrella skill + specialist workflows + `references/` + evals). First ship a core runtime + 1–2 showcase toolkits (Gmail, GitHub). Expand by adding skill packs, not new core tools per app.

**Tech Stack:** Hermes plugin API (`plugin.yaml`, `register(ctx)`, tools/hooks/commands/skills), Composio Python SDK (session/tools/execute; MCP only as optional later path), pytest, optional local Composio CLI for smoke only.

**Repo / install target:**
- Dev home: `/Users/kamell/Documents/Projects/agents/hermes-composio/`
- Runtime install path: symlink or copy into `~/.hermes/plugins/composio/`
- **Not** merged into `NousResearch/hermes-agent` core (third-party product plugin policy)

**Codex references studied:**
- `/Users/kamell/.codex/plugins/cache/openai-curated-remote/gmail/0.1.5/`
- `/Users/kamell/.codex/plugins/cache/openai-curated/github/11c74d6b/`
- Skill patterns: umbrella `SKILL.md`, specialist skills, `references/*.md`, write-safety rules, bounded URL resolution, evals JSON, connector binding via `.app.json`

**Hermes constraints that shape the design:**
1. Prompt caching is sacred: do **not** register hundreds of Composio tools into every turn.
2. Plugin skills registered via `ctx.register_skill()` are **namespaced**, **read-only**, and **not auto-listed** in `<available_skills>`. Discovery must be designed, not assumed.
3. Prefer SDK over Composio CLI for production runtime (CLI has no app-runtime SLA).
4. Secrets in `.env` / auth store; behavior in `config.yaml` / plugin config.
5. Third-party SaaS plugins ship standalone.

---

## Product shape (what we are building)

### Layer A — Core plugin runtime (`composio`)
Stable, tiny model-facing tool surface:

| Tool | Purpose |
|------|---------|
| `composio_status` | auth + connected accounts + enabled toolkits + active user_id |
| `composio_search` | natural-language tool discovery against Composio catalog / session tools |
| `composio_schema` | fetch input schema for one tool slug |
| `composio_connect` | start/link flow for a toolkit (returns URL / next step) |
| `composio_execute` | execute a known tool slug with args JSON |
| `composio_proxy` | optional authenticated raw API call when slug is missing but endpoint is known |
| `composio_connections` | list/select active connected accounts |

Optional later (v1.5+): `composio_listen` / trigger helpers. Not in v1.

### Layer B — Operator UX
- Slash: `/composio status|connect|search|whoami`
- CLI: `hermes composio login|status|connect <toolkit>|disconnect|doctor`
- Config under `plugins.composio` or plugin-local config:
  - `user_id` strategy (`profile` default, `static` override; multi-profile ready from day one)
  - toolkit allowlist
  - dangerous-action policy (send/delete/pay)
  - default account selection
  - result size limits / redaction

### Layer C — Codex-style skill packs
Skills teach *how* to use the runtime well for each app.

Structure deliberately mirrors Codex Gmail:

```text
skills/
  composio/                         # umbrella router skill
    SKILL.md
    references/
      auth-and-accounts.md
      search-execute-pattern.md
      write-safety.md
      error-recovery.md
  composio-gmail/                   # toolkit umbrella
    SKILL.md
    references/
      search-workflow.md
      pasted-link-workflow.md
      reply-workflow.md
      label-actions.md
      self-delivery.md
    evals/evals.json
  composio-gmail-inbox-triage/      # specialist workflow
    SKILL.md
  composio-github/
    SKILL.md
    references/
      ...
  composio-github-pr-triage/
    SKILL.md
```

### Layer D — Safety / policy
- Read-by-default.
- Explicit confirmation language for send/delete/archive/pay/invite.
- Toolkit + tool allowlists.
- Result truncation + secret redaction in tool returns.
- No silent multi-account writes.

---

## Design decisions (locked for v1 unless Kamell overrides)

### D1. Meta-tools, not full catalog injection
**Decision:** register ~6 tools max.
**Why:** Hermes pays tool-schema cost every turn; Composio catalogs are huge; Codex quality comes from skills + a few reliable tools, not dumping every endpoint.

### D2. SDK-first runtime
**Decision:** Composio Python SDK (`Composio()`, `create(user_id)`, execute/search/connect).
**Why:** Composio docs warn against building production runtimes on the CLI.
**CLI role:** optional `hermes composio doctor` fallback and human bootstrap only.

### D3. Skills carry the Codex quality bar
Steal these patterns from Gmail/GitHub plugins:
- **Trigger-rich frontmatter `description`** (when to load / use)
- **Umbrella skill routes to specialists**
- **Progressive disclosure via `references/`** (only load when needed)
- **Preferred deliverables + output conventions**
- **Write safety section**
- **Exact tool preference order** (search → shortlist → read bodies → act)
- **Bounded URL/token resolution** with fast-fail recovery
- **Evals** as behavioral contracts, not fluff
- **Honest capability boundaries** (what is *not* supported)

### D4. Discovery strategy for Hermes plugin skills
Because plugin skills are not auto-indexed in Hermes’ system prompt:

**Locked decision (preferred long-term, ship in v1):**
1. Keep all quality packs **plugin-bundled only** via `ctx.register_skill()` as `composio:<name>`. Do **not** copy/install skills into the global Hermes skills tree.
2. Add a **lightweight keyword router hook** (`pre_llm_call`) that, on relevant turns only, injects a short discovery hint such as: load `composio:composio` / the matching toolkit skill, then use the meta-tools.
3. Tool descriptions on `composio_search` / `composio_execute` still mention loading the matching composio skill first, as a second discovery path if the hook misses.

**Router requirements:**
- Low noise: fire only on clear toolkit/intent keywords (gmail, inbox, email, github, pr, issue, composio, connected apps, etc.).
- Short injection: a few lines max, never dump full skill bodies into context.
- Idempotent per turn / avoid repeated spam once the skill is already loaded or the hint was already injected recently in-session.
- Configurable: `composio.router.enabled` default **on**; allow disable without removing skills.
- Testable: unit tests for match/no-match and payload shape.
- No global-skills fallback path in v1 unless the router proves insufficient after real use.

### D5. User identity mapping
**Locked decision:** assume a **single human user** day to day, but make identity **multi-profile-ready from day one**.

- Default `user_id` strategy: `profile` → stable id derived from active Hermes profile, e.g. `hermes-<profile-name>` (`hermes-default`, `hermes-hazel`, …).
- Optional `static` override in config for an explicit Composio user id when needed.
- Resolve identity through one function (`resolve_user_id(ctx)`) used by every tool/CLI path. No hardcoded `"default"` scattered in handlers.
- Persist connection/account preferences **per profile** (Hermes profile home / plugin state), not in a global singleton that collides across profiles.
- v1 product assumption: one human, one active profile per running agent. Do not build full multi-tenant gateway identity mapping yet.
- Keep a clean extension point for later `gateway_user` / `platform:chat_id` mapping without rewriting client code. Stub the strategy enum and document it; implement only `profile` + `static` in v1.
- Doctor/status must print the resolved `user_id`, strategy, and active Hermes profile so multi-profile debugging is obvious.

### D6. Scope of first toolkits
Ship runtime + **Gmail** + **GitHub** skill packs first.
Calendar/Drive/Slack/Stripe are follow-ons that copy the pack template.

### D7. Distribution
**Locked decision:** standalone repo at:

`/Users/kamell/Documents/Projects/agents/hermes-composio`

Install:
```bash
hermes plugins install /Users/kamell/Documents/Projects/agents/hermes-composio
# or symlink ~/.hermes/plugins/composio -> repo
hermes plugins enable composio
```

---

## Target repository layout

```text
/Users/kamell/Documents/Projects/agents/hermes-composio/
├── README.md
├── LICENSE
├── pyproject.toml                 # optional deps: composio SDK
├── plugin.yaml
├── __init__.py                    # register(ctx)
├── schemas.py                     # tool schemas
├── tools.py                       # handlers
├── client.py                      # Composio SDK wrapper
├── auth.py                        # env/config/user_id resolution
├── policy.py                      # allowlists + dangerous action gates
├── config.py                      # load plugin config from hermes config
├── cli.py                         # hermes composio ...
├── slash.py                       # /composio
├── redaction.py
├── hooks.py                       # pre_llm_call keyword router (v1, on by default)
├── skills/
│   ├── composio/
│   ├── composio-gmail/
│   ├── composio-gmail-inbox-triage/
│   ├── composio-github/
│   └── ...
├── tests/
│   ├── test_client_unit.py
│   ├── test_tools_contract.py
│   ├── test_policy.py
│   ├── test_skill_pack_layout.py
│   └── fixtures/
├── evals/                         # skill behavioral evals (Codex-style)
│   ├── gmail.json
│   └── github.json
└── docs/
    ├── ARCHITECTURE.md
    ├── SKILL_AUTHORING.md         # how to add a toolkit pack like Codex
    └── SECURITY.md
```

---

## Codex → Hermes skill translation rules

When porting a Codex plugin skill pack:

| Codex pattern | Hermes adaptation |
|---|---|
| Connector tools (`search_emails`, …) | Map to Composio tool slugs via a **tool map table** in the skill (`GMAIL_FETCH_EMAILS` etc.), never invent slugs |
| `.app.json` connector binding | `plugin.yaml` + `composio_connect` + toolkit allowlist |
| `agents/openai.yaml` UI metadata | skip or put in README only (Hermes has no equivalent UI bundle yet) |
| `skills/*/SKILL.md` | same structure under plugin `skills/` |
| `references/*.md` | same progressive disclosure |
| `evals/evals.json` | keep; run via custom checker or manual harness |
| App-specific write safety | keep almost verbatim, swap tool names |
| “Use the Gmail app from this plugin” | “Use `composio_execute` with mapped Gmail slugs after `composio_status` shows gmail connected; load `composio:composio-gmail` first” |

### Skill authoring template (required sections)
Every toolkit umbrella skill must include:
1. YAML `name` + long `description` (trigger phrases)
2. Overview
3. Preferred deliverables
4. Workflow / specialist skill table
5. Reference notes table
6. Core analysis pattern with **ordered tool strategy**
7. Write safety
8. Output conventions
9. Example requests
10. Light fallback (auth/account mismatch)

Specialist skills stay short: overview, numbered workflow, heuristics, output rules, link back to umbrella.

---

## Phased build plan

### Phase 0 — Spike (throwaway, 1 session)
**Objective:** prove SDK auth + one Gmail read path on Kamell’s machine.

**Steps:**
1. Install Composio SDK in a throwaway venv under the labs project.
2. `composio login` / API key into Hermes `.env` candidate names (`COMPOSIO_API_KEY`).
3. Manually: create session, list connections, search “unread gmail”, execute one read-only tool.
4. Record real tool slug names and response shapes into `docs/SPIKE_NOTES.md`.
5. Stop. No Hermes plugin registration yet.

**Done when:** one real Gmail fetch returns via SDK with documented slug + sample JSON (redacted).

### Phase 1 — Plugin skeleton + status/connect
**Objective:** installable Hermes plugin that can auth and report connection state.

**Files:**
- Create: `plugin.yaml`, `__init__.py`, `client.py`, `auth.py`, `config.py`, `schemas.py`, `tools.py` (`composio_status`, `composio_connect`, `composio_connections`)
- Create: `tests/test_status_unit.py`

**Behavior:**
- `requires_env` for `COMPOSIO_API_KEY` (rich format + URL)
- `check_fn` gates tools when unconfigured
- JSON-only handler returns
- `hermes composio doctor` prints key present, SDK importable, user_id, connections

**Done when:**
```bash
hermes plugins enable composio
hermes composio doctor
# in chat: ask status → composio_status works
```

### Phase 2 — Search / schema / execute core
**Objective:** complete meta-tool loop.

**Add tools:** `composio_search`, `composio_schema`, `composio_execute`
**Add:** `policy.py` allowlist + dangerous-action classification
**Add:** result truncation/redaction
**Tests:** mocked SDK client; no network in unit tests

**Execute contract:**
```json
{
  "success": true,
  "toolkit": "gmail",
  "tool": "GMAIL_FETCH_EMAILS",
  "account_id": "...",
  "data": {},
  "warnings": []
}
```

Errors always structured:
```json
{"success": false, "error_type": "not_connected|invalid_args|policy_blocked|provider_error", "message": "...", "recovery": "..."}
```

**Done when:** unit tests pass; manual execute of one allowlisted read tool works.

### Phase 3 — Umbrella skill + operator commands
**Objective:** agent knows how to use the runtime.

**Create:**
- `skills/composio/SKILL.md` + references (auth, search-execute, write-safety, error-recovery)
- register skills in `__init__.py`
- `/composio` slash command
- keyword `pre_llm_call` router hook in `hooks.py` (default on, configurable)

**Umbrella skill content (outline):**
- When to use Composio vs native Hermes tools/MCP
- Always `composio_status` first if auth uncertain
- Discover with `composio_search` → `composio_schema` → `composio_execute`
- Never guess destructive args
- Load toolkit skill before non-trivial app work
- Map of shipped toolkit packs

**Done when:** fresh session can complete “what accounts are connected?” and “search tools for unread email” using skill guidance.

### Phase 4 — Gmail skill pack (Codex-quality port)
**Objective:** best-in-class Gmail workflows on top of Composio.

**Create:**
- `skills/composio-gmail/SKILL.md`
- references ported/adapted from Codex Gmail:
  - search-workflow
  - pasted-link-workflow
  - reply-workflow
  - label-actions
  - self-delivery
- `skills/composio-gmail-inbox-triage/SKILL.md`
- `evals/gmail.json` expectations adapted to Composio slugs
- `skills/composio-gmail/references/tool-map.md` mapping logical actions → Composio slugs

**Porting method:**
1. Keep Codex prose quality (buckets, confidence, write safety).
2. Replace connector tool names with mapped Composio execute guidance.
3. Where Composio lacks parity, document gap explicitly (no fake support).
4. Keep pasted-link bounded resolution philosophy even if underlying execute tools differ.

**Manual acceptance scripts (human-in-the-loop):**
- triage unread into Urgent / Needs reply / Waiting / FYI
- summarize a thread
- draft reply without sending
- refuse/send-gate a send unless explicit

**Done when:** Gmail pack matches Codex skill structure and passes manual scenarios + eval checklist.

### Phase 5 — GitHub skill pack
**Objective:** second toolkit proves the template generalizes.

**Create:** umbrella + at least one specialist (PR triage).
**Hybrid rule like Codex GitHub:**
- Composio connector-first for issues/PRs when available
- local `gh`/`git` only for gaps (Actions logs, current branch publish)
- route clearly; don’t pretend connector covers everything

**Done when:** “summarize open PRs” and “what needs attention” work with clear evidence.

### Phase 6 — Hardening + docs + install polish
- README with install, auth, examples, safety
- `docs/SKILL_AUTHORING.md` template for next toolkit
- security review: redaction, allowlists, confirmation policy
- `hermes composio doctor` comprehensive
- optional MCP bridge spike notes (deferred implementation)
- version `0.1.0` tag

### Phase 7+ (explicitly out of v1)
- Google Calendar / Drive / Slack / Stripe packs
- multi-user gateway identity mapping
- full marketplace UI
- auto-generating skills from Composio schemas (maybe assistive, never sole quality source)
- deep trigger/webhook automation product

---

## Detailed implementation tasks (execution order)

### Task 1: Scaffold standalone project
**Files:** create repo tree, `README.md` stub, `plugin.yaml`, empty package modules, `pyproject.toml` with `composio` dependency optional/extras.
**Verify:** directory exists; `plugin.yaml` validates mentally against Hermes plugin fields.

### Task 2: Config + auth resolution
**Files:** `config.py`, `auth.py`
**Rules:**
- read `COMPOSIO_API_KEY` from env
- `user_id` via `resolve_user_id()` with strategy `profile` (default) or `static`
- multi-profile isolation: no shared mutable connection cache keyed only by process globals
- config path: Hermes config key `composio:` (or `plugins.composio`) documented in README
**Test:** unit test defaults and override precedence.

### Task 3: SDK client wrapper
**Files:** `client.py`
**API surface:**
- `status()`
- `list_connections()`
- `link(toolkit)`
- `search(query)`
- `get_schema(tool_slug)`
- `execute(tool_slug, args, connected_account_id=None)`
**Test:** mock underlying SDK; ensure errors normalize.

### Task 4: Policy engine
**Files:** `policy.py`
- toolkit allowlist (default: open in dev, recommend explicit in prod)
- dangerous tools regex/slug sets (`SEND`, `DELETE`, `REMOVE`, payment-ish)
- `require_confirmation` flag echoed to model (policy does not auto-send)
**Test:** blocked toolkit, dangerous classification.

### Task 5: Tool schemas + handlers
**Files:** `schemas.py`, `tools.py`, `__init__.py`
Register tools with one toolset `composio`.
Handlers always JSON strings; catch all exceptions.

### Task 6: CLI + slash commands
**Files:** `cli.py`, `slash.py`
- `hermes composio doctor|status|connect|login-help`
- `/composio status|connect <toolkit>`

### Task 7: Skill registration loader
**Files:** `__init__.py` skill discovery loop
Register each `skills/*/SKILL.md` via `ctx.register_skill`.
Add test that all packs have required sections.

### Task 8: Core umbrella skill content
Write `skills/composio/**` to Codex quality bar.

### Task 9: Gmail pack port
Translate Codex Gmail skills/references/evals; build tool-map from spike notes.

### Task 10: GitHub pack
Same template; hybrid local `gh` guidance.

### Task 11: Keyword discovery router hook
`pre_llm_call` keyword router (gmail/inbox/github/pr/composio/connected apps) injects a short hint to load `composio:composio` / the matching toolkit skill.
- Default **on**
- Configurable via `composio.router.enabled`
- Low-noise matching + in-session de-dupe
- Unit tests for match tables and injection payload
- No global skills-tree install path

### Task 12: Integration smoke (manual)
Enable plugin, reconnect Gmail/GitHub via Composio, run scripted prompts, capture transcript notes.

### Task 13: Docs + security pass
README, ARCHITECTURE, SECURITY, SKILL_AUTHORING. Redact samples.

---

## Skill content standards (non-negotiable quality bar)

Lifted from Codex Gmail/GitHub and required for every pack we ship:

1. **Description is a router.** Frontmatter `description` must list concrete user intents.
2. **Ordered tool strategy.** Prefer search/list → shortlist → body/thread → draft → explicit mutate.
3. **Confidence + scope.** “from the most recent 15 inbox messages,” never fake omniscience.
4. **Write safety.** Send/archive/delete/label/pay require clear user intent; draft by default.
5. **Bounded link handling.** Exact supported URL shapes only; fast-fail with recovery asks.
6. **Specialists stay thin.** Umbrella owns shared rules; specialists own one job.
7. **References are progressive.** Do not dump all edge cases into main SKILL.md.
8. **Evals encode contracts.** Especially link resolution, no-broad-search rules, stop conditions.
9. **Gaps are explicit.** If Composio can’t do Actions logs or arbitrary Gmail URL mapping, say so.
10. **Output formats are specified.** Buckets, thread briefs, PR triage tables, ready-to-send drafts.

---

## Gmail v1 tool-map approach

During Phase 0 spike, build a table like:

| Logical action | Preferred Composio slug(s) | Notes |
|---|---|---|
| Search mailbox | `GMAIL_FETCH_EMAILS` / search variant | confirm real slug from SDK |
| Read message | … | |
| Read thread | … | |
| List labels | … | |
| Create draft | … | |
| Send | … | dangerous |
| Modify labels | … | dangerous-ish |

Skill text should tell the model to call `composio_schema` when unsure rather than invent fields.

---

## Testing strategy

### Unit
- client error normalization
- policy allow/deny
- handler argument validation
- redaction
- skill pack layout linter (required headings, frontmatter name match dir)

### Contract / evals
Codex-style expectations, e.g.:
- pasted Gmail search URL → no execute spam; ask for fetchable identifiers
- triage request → status/connect check → search → bucketed output
- “send this” without explicit send intent → draft only

### Manual smoke matrix
| Prompt | Expect |
|---|---|
| “what composio accounts do I have?” | status tool, readable summary |
| “triage my unread gmail” | loads gmail skills pattern, buckets, scope stated |
| “draft reply to X, don’t send” | draft, no send execute |
| “send it” | only then send path / confirmation |
| “summarize open PRs in org/repo” | github pack behavior |

### Non-goals for tests
No live credential requirement in CI. Network tests marked optional/manual.

---

## Security model

1. API key only in `.env`.
2. No packing tokens into skills or repo.
3. Tool results truncated (e.g. 30–50KB) with clear `truncated: true`.
4. Redact bearer tokens / passwords in returned payloads when obvious.
5. Dangerous execute requires either:
   - user utterance explicitly authorizing the side effect, or
   - interactive confirm via `clarify` when available
6. Default deny for toolkits outside allowlist once we leave open-dev mode.
7. Log toolkit/tool/account_id, not full email bodies, at info level.

---

## Alternatives considered (and rejected for v1)

| Alternative | Why not v1 |
|---|---|
| Register all Composio tools as native Hermes tools | destroys prompt cache / context |
| CLI-only skill with no plugin | fine for spike, weak auth UX + fragile runtime |
| MCP-only bridge | possible later; skills still needed for quality; SDK meta-tools give better control |
| One giant “composio does everything” skill | Codex shows specialists + references win |
| Auto-generated skills from schemas alone | schemas ≠ workflow quality |
| Core Hermes PR with Composio bundled | violates third-party plugin policy |

---

## Success criteria for v1

1. Installable/enableable Hermes plugin in <5 minutes with API key.
2. ≤8 model-facing tools total.
3. `composio status/search/schema/execute` loop works.
4. Gmail pack reaches near-Codex skill quality for triage/summarize/draft.
5. GitHub pack proves template reuse.
6. No silent sends.
7. Docs explain how to add Slack/Calendar pack in one afternoon.
8. Unit tests green without network.

---

## Open questions for Kamell (resolve before/during Phase 0–1)

All resolved during implementation kickoff.

### Resolved decisions (do not reopen unless asked)
- **D4 discovery:** plugin-bundled skills + lightweight keyword router hook in v1.
- **D5 identity:** single-user product assumption; multi-profile-ready identity from day one (`profile` / `static`).
- **D7 path:** `/Users/kamell/Documents/Projects/agents/hermes-composio`.
- **API key / login:** personal simple path — `COMPOSIO_API_KEY` + `hermes composio connect <toolkit>` OAuth URL.
- **Toolkits:** ship gmail + github allowlist; easy to extend via config + skill packs.
- **Send/danger policy:** confirm required (`confirmed=true`) unless Hermes yolo / approvals.mode=off.
- **Repo visibility:** public-ready standalone repo.
- **Accounts:** single-account per toolkit in v1.

---

## Suggested first execution slice after approval

Do **Phase 0 + Phase 1 only**:
- spike real Composio Gmail read
- scaffold plugin
- status/connect/doctor
- no skill packs yet beyond a stub umbrella

Then pause for review before Phase 2–4 skill porting (where most of the Codex-quality work lives).

---

## Appendix A — Codex Gmail structure we are mirroring

```text
gmail/
  .codex-plugin/plugin.json      → plugin.yaml + README metadata
  .app.json                      → composio toolkit connect + allowlist
  README.md
  assets/
  skills/
    gmail/SKILL.md               → composio-gmail/SKILL.md
    gmail/references/*           → same
    gmail/evals/evals.json       → evals/gmail.json
    gmail-inbox-triage/SKILL.md  → composio-gmail-inbox-triage/SKILL.md
  tests/                         → tests/ + skill linter
```

## Appendix B — Hermes registration sketch (illustrative, not implement yet)

```python
def register(ctx):
    for name, schema, handler in TOOLS:
        ctx.register_tool(
            name=name,
            toolset="composio",
            schema=schema,
            handler=handler,
            check_fn=composio_configured,
        )
    skills_dir = Path(__file__).parent / "skills"
    for child in sorted(skills_dir.iterdir()):
        skill_md = child / "SKILL.md"
        if child.is_dir() and skill_md.exists():
            ctx.register_skill(child.name, skill_md)
    ctx.register_cli_command(...)
    ctx.register_command("composio", ...)
    ctx.register_hook("pre_llm_call", router_hook)  # keyword discovery; config-gated
```

## Appendix C — Why this is “similar to Codex plugins” without copying their runtime

Codex plugins bundle **connector + skills + hooks + marketplace UX**.
Hermes already has connectors-as-tools (native/MCP/plugins) and skills and hooks, but split across surfaces.

This project recreates the *product composition* that makes Codex plugins feel good:
- thin authenticated action surface
- excellent workflow skills
- progressive references
- eval contracts
- explicit write safety

It does **not** reimplement Hermes’ plugin system, and it does **not** require a marketplace to be useful on day one.
