# PROJECT_KNOWLEDGE.md — AI Autonomous Supply Chain Ecosystem

**This is the single permanent source of truth for this project.** Read it before every development session. Update it whenever implementation or architecture changes. Never create a competing architecture/spec document — extend this one.

Last updated: 2026-11-29 (Phases 1–9 complete — real multi-agent pipeline live and verified end-to-end against live LLM providers)

---

## 1. Project Identity and Overview

**Project Name:** AI Autonomous Supply Chain Ecosystem
**Core Product:** AI-Powered Supply Chain Exception Resolution and Dynamic Reallocation Engine.
**Repository:** https://github.com/Pratiksawant14/AASC (branch `main`)
**Deployment target:** Local-only for now. No cloud hosting. Runs as: FastAPI backend (`localhost:8000`) + Next.js frontend (`localhost:3000`) + local PostgreSQL (`localhost:5432`, db `aasc`).

Primary workflow:

```
Supplier Delivery Delay
  → Exception Registration
  → Supply-Chain Context Identification
  → AI-Assisted Impact Analysis
  → Recovery Option Generation
  → What-If Scenario Comparison
  → Decision Validation
  → Human Approval
  → Execution Status Tracking
  → Audit Trail
```

Long-term objective: evolve into an intelligent orchestration platform that detects disruptions, evaluates network-wide consequences, recommends recovery actions, and coordinates controlled execution — complementing (not replacing) ERP/WMS/TMS/procurement systems.

---

## 2. Business Problem

Supply-chain planners discover disruptions (supplier delays, customs holds, quality holds) manually and resolve them using tribal knowledge and spreadsheets. There is no system that: (a) consolidates the operational context of a disruption automatically, (b) quantifies downstream impact, (c) proposes multiple feasible recovery options with transparent trade-offs, and (d) keeps a traceable record of what was decided, by whom, and why. This project builds that system as a decision-support layer, with a human planner always in control of consequential actions.

---

## 3. Project Objectives

- Register and classify supply-chain exceptions.
- Automatically assemble the relevant operational context (supplier, PO, inventory, affected orders).
- Produce AI-assisted impact analysis grounded in real data, not invented numbers.
- Generate multiple recovery options using deterministic calculations, explained by an LLM.
- Let a planner compare options side by side and approve, reject, or modify.
- Track execution status distinctly from "approved" (proposed → approved → simulated/executed).
- Maintain a full audit trail with AI decision provenance (model, prompt version, inputs/outputs).

---

## 4. Product Vision / Long-Term Goal

A governed, explainable, multi-agent decision layer that sits above ERP/WMS/TMS systems, continuously watches for disruptions, and proposes bounded, human-approved recovery actions — eventually integrating read/write adapters for real enterprise systems (SAP, Odoo, WMS/TMS) behind explicit authorization.

---

## 5. Research Findings / Market Gaps (carried from MVP phase)

- Existing ERP/WMS tools detect delays but don't reason about cross-entity impact or propose ranked recovery alternatives.
- Planners lack a single place that shows "what changed, what it affects, what are my options, what did we decide, and why."
- AI copilots in this space tend to either hallucinate numbers or require full ERP integration before they're useful — there is a gap for a decision-support layer that works with partial data and is explicit about what's missing.

---

## 6. MVP Scope (what the original MVP baseline delivered — commit `dd92596`)

A demo-only, in-memory FastAPI backend + Next.js frontend implementing the exception workflow UI with **fully hardcoded/simulated** impact analysis and recovery options (see Section 7 for exact gaps). This commit remains in git history as the baseline; this document tracks the production refactor on top of it.

---

## 7. Current Implemented Features — AS INSPECTED AT REFACTOR START

Verified by reading the actual code (not assumed from the UI):

| Area | Actual state found |
|---|---|
| Backend framework | FastAPI, 4 routers: `dashboard`, `supply_chain`, `exceptions`, `auth`. `backend/main.py` wires them with permissive CORS for `localhost:3000`. |
| Persistence | **None.** `backend/data/seed.py` holds plain Python lists (`SUPPLIERS`, `INVENTORY`, `PURCHASE_ORDERS`, `EXCEPTIONS`, `AUDIT_LOGS`, `METRICS`, `ACTIVITY`) mutated in-process. Resets on every server restart. No database, no ORM, no migrations. |
| Auth | **Fake.** `routers/auth.py` has a hardcoded `MOCK_USERS` dict, accepts literally the string password `"password"` for two emails, and returns `f"mock-token-{uuid4()}"` — a random string that is never verified on any subsequent request. No route actually checks the token. |
| AI / LLM integration | **None exists.** `exceptions.py` `analyze-impact` and `recovery-options` endpoints call `time.sleep(2)` to fake latency and return a **hardcoded literal dict** (with one f-string interpolating `delay_days`/`supplier_name`). No LLM API is called anywhere in the codebase. |
| Multi-agent orchestration | **None.** No LangGraph, no agent modules, no shared state object — the "AI Orchestrator" string is just a label used in audit-log actor fields. |
| Recovery scenario engine | **None.** The two recovery options returned are static literals with made-up costs ("$12,500 premium") not derived from any data. |
| Human approval | Partial / cosmetic. `approve-recovery` sets `exception["status"] = "Action Executed"` **immediately on approval** — there is no distinct "approved" vs "executed" state, no approver identity capture beyond a free-text field, no status-transition validation. |
| Audit trail | Real logic, fake data. `log_audit_event()` genuinely appends structured events with timestamps — this part is sound in principle, but it writes to the in-memory list, so it's lost on restart, and the "actor" fields describe AI actions that never happened. |
| Frontend | Next.js 16 (App Router) + React 19 + Tailwind 4. Pages: `page.tsx` (dashboard), `exceptions/` (list, register, detail with `ImpactAnalysis`, `RecoveryWorkspace`, `ExecutionStatusPanel`, `AuditTimeline` sub-components — this is the real, wired MVP flow), `suppliers/`, `inventory/`, `login/`. **7 pages are literal placeholders** using a shared `PlaceholderPage` component with no backend wiring at all: `purchase-orders`, `warehouses`, `settings`, `simulations`, `ai-insights`, `approvals`, `audit-trail` (top-level nav item — distinct from the per-exception `AuditTimeline`, which is real). |
| Frontend auth | `AuthContext` stores whatever token/user `login()` is given in `localStorage`; it does not validate tokens, and no API call in `lib/api.ts` attaches an `Authorization` header. Backend has no route protection to enforce anyway. |
| Dependencies | Backend: `fastapi==0.111.0`, `uvicorn==0.30.1`, `pydantic==2.7.4` — nothing else. Frontend: `next`, `react`, `react-dom`, Tailwind — no state/data libraries, no component library, no HTTP client beyond `fetch`. |

**Conclusion of inspection: the MVP is a UI-complete, logic-empty demo shell for the core workflow.** Everything in Sections 8–34 below describes work being built fresh in this refactor — nothing in those sections should be read as already-existing unless explicitly marked "implemented" with a file reference.

---

## 8. Existing System Architecture (pre-refactor)

```
Next.js (fetch, no auth header) ──HTTP──> FastAPI routers ──> in-memory Python lists (seed.py)
                                                           └─> hardcoded dict literals ("AI" responses)
```

No database tier, no AI tier, no orchestration tier, no auth tier.

---

## 9. Target System Architecture

```
Next.js (App Router)                      FastAPI (routers = thin controllers)
  AuthContext (JWT in localStorage)  ──>     /api/auth        -> DB-backed users, bcrypt, JWT
  Agent Execution Trace UI           ──>     /api/exceptions  -> LangGraph orchestrator
  Exceptions / Impact / Recovery /           /api/supply-chain-> SQLAlchemy models
  Approval / Audit UI                        /api/dashboard
                                                   |
                                                   v
                                     LangGraph orchestration graph
                                     (Monitor -> Context -> [parallel: inventory, supplier]
                                      -> Resolution/Scenario -> Human Approval Gate
                                      -> Execution Governance -> Audit)
                                                   |
                                      Deterministic calc service (pure Python, no LLM)
                                                   |
                                      LLM provider abstraction (OpenRouter | Gemini)
                                                   |
                                     PostgreSQL (SQLAlchemy + Alembic migrations)
```

Key principle: LLM is used only for language understanding, classification, and explanation. All arithmetic (inventory shortage, cost deltas, delivery-time deltas, feasibility) is computed by deterministic Python functions in `backend/services/calculations.py`, and the LLM is given the computed numbers to explain — never asked to produce them.

---

## 10. Technology Stack and Actual Dependencies

**Backend (Python 3.13):**
- FastAPI, Uvicorn (existing, kept)
- Pydantic v2 (existing, kept) — used for all agent I/O schemas
- SQLAlchemy 2.x + Alembic — new, real persistence
- psycopg (binary) — Postgres driver
- passlib[bcrypt] — password hashing
- PyJWT — token issuance/verification
- LangGraph + langchain-core — agent orchestration
- httpx — LLM provider HTTP calls (OpenRouter REST API, Gemini REST API)
- python-dotenv — env loading
- pytest, pytest-asyncio — testing

**Frontend:** Next.js 16, React 19, Tailwind 4 (unchanged — preserved per instructions, not rebuilt).

**Database:** PostgreSQL, local instance, database `aasc`, connection via `DATABASE_URL` in `backend/.env` (not committed). Schema created via Alembic migration `11f66bb5d5be_initial_schema.py`, seeded via `backend/db/seed.py`.

**LLM providers (both live-tested, not placeholders):**
- OpenRouter — `LLM_PROVIDER=openrouter`, `LLM_MODEL=nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`. Verified working with real completions.
- Google Gemini — `GEMINI_MODEL=gemini-3.1-flash-lite`, `GEMINI_API_KEY` set. Verified working with real completions (note: several newer Gemini model names, e.g. `gemini-2.0-flash`/`gemini-2.5-flash`, returned 404 "no longer available to new users" — the API has moved faster than this assistant's knowledge cutoff; `gemini-3.1-flash-lite` and `gemini-flash-lite-latest` were confirmed live via direct API probing, not assumed).

Active provider is selected only via `LLM_PROVIDER` in `.env` (currently `openrouter`) — **no silent fallback or auto-switching between providers at runtime.** Free-tier OpenRouter models can return HTTP 429 (temporary upstream rate limiting) — `llm/openrouter_provider.py` surfaces this as `LLMQuotaExceededError`, which propagates to the API caller as a 502, never retried in a loop and never silently swapped to Gemini. Paid keys will replace free-tier keys later without code changes (same env var names).

---

## 11–14. Agent Responsibilities, I/O, Orchestration, Shared State

| Agent | File | Status | Prompt version | LLM call? |
|---|---|---|---|---|
| Monitor / Exception Analysis | `backend/agents/monitor_agent.py` | **implemented, live-tested** | `monitor_agent_prompt_v1` (`backend/agents/prompts/monitor_agent_prompt.py`) | Yes — classifies the exception as given, never invents fields |
| Context and Routing | `backend/agents/context_agent.py` | **implemented, live-tested** | `context_agent_prompt_v1` | `build_context()` is pure deterministic DB retrieval (no LLM); `run()` makes one LLM call to narrate the already-computed context + impact numbers |
| Resolution and Scenario | `backend/agents/resolution_agent.py` | **implemented, live-tested** | `resolution_agent_prompt_v1` | One LLM call per analysis run to explain the deterministically-computed recovery options (never computes the numbers itself) |
| Execution and Governance | `backend/agents/execution_agent.py` | **implemented, live-tested** | `execution_agent_prompt_v1` | One LLM call on approval to produce the approval-support rationale/governance notes |

Each prompt file defines role, objective, business context, responsibilities, restrictions (never invent data), and the exact JSON output schema — matching `backend/schemas/agent_io.py` (`ExceptionClassification`, `ImpactNarrative`, `RecoveryExplanationBatch`, `ExecutionRecommendation`), all Pydantic-validated via `llm/base.py::generate_structured`. An invalid/unparseable LLM response raises `LLMInvalidResponseError` and is never silently accepted.

**Orchestration graph:** `backend/orchestration/graph.py`, built with LangGraph's `StateGraph`. Shared state schema: `backend/schemas/state.py` (`GraphState` TypedDict with `Annotated[..., operator.add]` reducers on `agent_execution_records`/`errors`/`warnings` so the two parallel branches can each append without clobbering each other — this was a real bug caught and fixed during implementation, see Section 31).

Real graph shape, as implemented:
```
validate_input ──(conditional: errors? → failed / else → monitor)
monitor → context_routing → [inventory_analysis, supplier_analysis]  (parallel branches)
       → impact_consolidation → resolution → scenario_validation → END
```
`build_analysis_graph(db, exc)` is a per-request factory (closures capture the request's DB session and the `Exception_` row) rather than a single module-level singleton graph — documented design choice, see Section 32. A separate, simpler path (`routers/exceptions.py::approve_recovery`) runs the Execution and Governance Agent synchronously on approval; it is not itself a LangGraph node because it's a single linear step gated entirely by the human approval HTTP call, not part of the automatic analysis fan-out.

Every node writes an `AgentRecord` (agent name, execution order, status, input/output summary, prompt version, LLM provider/model, duration, validation result, error) which is persisted to the `agent_execution_logs` table and exposed via `GET /api/exceptions/{id}/agent-trace` — this is what the frontend's Agent Execution Trace UI renders directly, with no fabricated/animated steps.

---

## 15–20. Data, Schemas, Recovery Methodology, Database Design

Database models, **implemented and migrated**, in `backend/db/models.py`: `User`, `Supplier`, `Material`, `Warehouse`, `Inventory`, `PurchaseOrder`, `Exception_`, `ImpactAnalysis`, `RecoveryOption`, `ApprovalRecord`, `ExecutionRecord`, `AgentExecutionLog`, `PromptVersion`, `AuditLogEntry`. (`ScenarioComparison` from the original target list was folded into a computed response field — `scenario_comparison` in `GraphState` / the `/recovery-options` response — rather than a separate table, since its content is fully derivable from the persisted `RecoveryOption` rows and didn't need its own durable identity.)

Recovery methodology — **implemented** in `backend/services/calculations.py`:
- `compute_impact(db, exc)` — deterministic shortage calculation. Demand warehouse is inferred (documented assumption, since POs don't record a destination warehouse in this data model) as the warehouse with the least surplus above its reorder point for the ordered material.
- `generate_recovery_options(db, exc, impact)` — up to 4 strategies, **each only generated if the underlying data actually supports it** (per spec rule "only propose strategies supported by available operational information"):
  - *Reallocate Available Inventory* — only if another warehouse has real surplus stock for that material.
  - *Alternative Approved Supplier* — only if another supplier has a historical PO for that material in the DB; cost is computed from that real historical unit price, never invented. If no historical price exists, cost is `null`/"unknown", never estimated.
  - *Expedite Supplier Shipment* — uses one documented business-rule constant (`EXPEDITE_RECOVERY_FRACTION = 0.5`), exposed in `calculation_reference` so it's auditable, not hidden.
  - *Partial Fulfillment* — only if there is any stock at all at the primary warehouse.
- Business-rule constants (`INTER_WAREHOUSE_TRANSFER_DAYS`, `EXPEDITE_RECOVERY_FRACTION`) are the only non-DB-sourced numbers in the whole calculation layer, and both are named constants with inline rationale, not LLM output.

Seed data (`backend/db/seed.py`) is clearly labeled **sample/demo data**: every seeded row sets `is_sample_data=True`, and the seed script refuses to run twice (checks for existing suppliers first).

---

## 21–27. API/Integration, Human-in-the-Loop, Security, Audit

**Auth (implemented):** `routers/auth.py` — real bcrypt password hashing (`security.py`, using the `bcrypt` package directly rather than `passlib`, which has a known incompatibility with `bcrypt>=4.0` — see Section 31), real JWT issuance/verification (`PyJWT`), `deps.py::get_current_user` as a FastAPI dependency protecting every exception/supply-chain/dashboard route. Frontend `lib/api.ts` attaches `Authorization: Bearer <token>` on every call; `AuthContext` re-validates the stored token against `GET /api/auth/me` on mount and clears it if invalid.

**Approval status machine (implemented)** — `backend/services/status_machine.py`, enum in `db/models.py::ExceptionStatus`:
```
Draft → Analysis in Progress → Recommendation Ready / Pending Approval → Approved → Execution Prepared → Simulated → Executed
                                                      ↘ Rejected                                        ↘ Failed
                                                                                                           ↘ Cancelled (from most states)
```
`validate_transition(current, new)` raises `InvalidStatusTransitionError` (surfaced as HTTP 409) on any disallowed jump — in particular **an agent can never jump straight from Draft/Analysis to Simulated/Executed**, which is exactly the governance property the spec requires and is covered by `tests/test_status_machine.py::test_cannot_skip_approval_gate`.

No ERP write integration exists. `POST /{id}/approve-recovery` always ends in status `Simulated` with `ExecutionRecord.is_simulated=True` — verified manually (see Section 28) that the real pipeline never marks anything `Executed` on its own.

**Audit (implemented):** `services/audit.py::log_event()` writes real `AuditLogEntry` rows (actor, event type, title, description, previous/new status, model identifier, prompt version, metadata) to Postgres on every meaningful transition (create, analyze, generate options, approve, reject, simulate). `GET /{id}/audit-history` returns them in full.

---

## 28. Testing and Evaluation Strategy

pytest suite under `backend/tests/`, **29/29 passing** as of this writing (`./venv/Scripts/python.exe -m pytest tests/ -v`), run against an isolated in-memory SQLite database (via `StaticPool`) — never against the real local `aasc` Postgres database, so test runs never touch demo/dev data.

| File | Covers |
|---|---|
| `test_calculations.py` | Scenarios A (delay + insufficient inventory), B (reallocation from another warehouse), C (alt supplier, higher cost, real cost delta), D (some strategies correctly withheld for lack of data), E (missing inventory data handled, not fabricated) |
| `test_status_machine.py` | Scenario G (rejection path) + governance: approval gate cannot be bypassed |
| `test_llm_base.py` | Scenario F (LLM provider failure) — quota-exceeded and malformed-response errors propagate, never swallowed or faked as success. Uses an in-test fake provider only (per rule: mocks allowed in tests, never in the running app) |
| `test_agent_schemas.py` | Agent output schema validation rejects invalid/incomplete LLM output |
| `test_api_integration.py` | Input validation (unknown supplier/PO → 404), auth hashing/JWT roundtrip, exception creation + listing, context retrieval, audit recording, Scenario H (approval blocked before analysis has run) |

**Deliberately not mocked in automated tests:** the LangGraph `/analyze-impact` and `/recovery-options` endpoints make real LLM calls by design. These were instead verified **manually, end-to-end, against live OpenRouter and Gemini APIs** during this session: full pipeline (Monitor → Context → parallel Inventory/Supplier analysis → Impact Consolidation → Resolution → Scenario Validation) run on `EXC-001`, producing a real 400-unit shortage calculation, 3 real LLM-explained recovery options persisted to Postgres, a real approval → `Simulated` execution transition, and a complete, accurate agent execution trace with real provider/model/duration/prompt-version data. Mocking every agent's LLM call in automated tests was judged to mostly test the mocks rather than the real wiring — documented here as the actual reasoning given the "mocks only in tests, never in the app" rule.

Frontend: `npx tsc --noEmit` clean, `npx eslint src` clean (one pre-existing unused-var warning in `exceptions/register/page.tsx`, unrelated to this refactor). All pages verified to return HTTP 200 against the real backend with no server errors (dashboard, login, exceptions list/detail/register, suppliers, inventory).

---

## 29. Completed Implementation

_(See git log for exact commits.)_

- [x] PROJECT_KNOWLEDGE.md created and kept current
- [x] Backend env/deps configured (`backend/.env`, `requirements.txt`, venv) — Postgres connection and both LLM provider keys live-tested
- [x] Database layer — SQLAlchemy models, Alembic migration applied, seed script run (labeled sample data)
- [x] Real authentication — bcrypt + JWT, route-protected, frontend wired with token attach + validation
- [x] LLM provider abstraction — OpenRouter + Gemini, both confirmed live, structured-output validation, explicit quota-error type
- [x] 4 agents + versioned prompts + Pydantic I/O schemas
- [x] LangGraph orchestration — real parallel branches (inventory/supplier analysis), conditional routing on validation failure, per-node execution logging
- [x] Human approval governance — status machine enforced server-side, approval gate cannot be bypassed, execution always recorded as `Simulated`
- [x] Frontend: Agent Execution Trace UI, impact analysis showing real computed shortage + LLM narrative, recovery option comparison with real numbers/assumptions/risks, reject flow, status-aware UI, all server-fetching pages converted to client-side fetch (required once real auth was enforced)
- [x] Tests: 29/29 passing, real scenario coverage A–H, frontend type-check + lint clean

## 30. Pending Implementation

- ERP/WMS/TMS live integration (explicitly out of scope this phase)
- Paid LLM tier (same env-var interface will accept it with no code change)
- Cloud deployment (explicitly local-only this phase)
- 7 frontend nav placeholders not touched this phase (see Section 31) — out of scope because Section 15 of the master spec only calls out Agent Execution Trace, Impact Analysis, Recovery Comparison, Approval/Governance, and Audit History as required UI extensions, all of which are done
- Bounded-autonomy auto-approval policies (deliberately not built — human approval is mandatory by design)

## 31. Known Bugs and Limitations

- **Found and fixed during implementation:** `passlib`'s bcrypt wrapper is incompatible with `bcrypt>=4.0` on this Python 3.13 install (`password cannot be longer than 72 bytes` error on a 7-character password — an upstream passlib/bcrypt version-detection bug). Resolved by hashing directly with the `bcrypt` package in `security.py` instead of going through passlib.
- **Found and fixed during implementation:** the LangGraph shared-state's `agent_execution_records`/`errors`/`warnings` lists needed `Annotated[list, operator.add]` reducers — without them, the two parallel branches (`inventory_analysis`, `supplier_analysis`) in the same superstep would conflict writing to the same key. Fixed in `schemas/state.py`.
- **Found and fixed during implementation:** `generate_recovery_options`'s reallocation strategy was reading `impact.primary_warehouse_id` before it was ever threaded through the graph state (always `None`), which would have let the primary warehouse itself be miscounted as a valid reallocation source. Fixed by adding `primary_warehouse_id` to `GraphState` and setting/reading it explicitly in `orchestration/graph.py`.
- Free-tier LLM keys (OpenRouter + Gemini) have real rate/quota limits — several specific free OpenRouter model slugs and several specific Gemini model names returned 404/429/503 during live probing (see Section 10) before a working model was found for each provider; this is normal free-tier churn, not a code bug. Calls fail loudly (`LLMQuotaExceededError`/`LLMRequestError`) rather than retry-looping or silently switching provider.
- 7 frontend nav pages (`purchase-orders`, `warehouses`, `settings`, `simulations`, `ai-insights`, top-level `approvals`, top-level `audit-trail`) remain placeholders — out of this phase's explicit scope (see Section 30).
- Browser-based UI testing (click-through) was not possible in this session — the Chrome extension bridge was not connected. Frontend correctness was instead verified via `tsc`/`eslint` (clean) and direct HTTP checks of every route against the real running backend (all 200, no server errors).

## 32. Important Technical Decisions

- **PostgreSQL** chosen over SQLite (user has local Postgres already; matches enterprise target architecture). Live local instance, database `aasc`.
- **LangGraph** chosen over hand-rolled orchestrator (fits FastAPI/Python backend, gives real conditional/parallel graph semantics matching the spec diagram).
- **Per-request graph factory** (`build_analysis_graph(db, exc)`) rather than one module-level singleton graph — lets node closures use the request's DB session and the specific `Exception_` row without serializing ORM objects through the JSON-safe shared state.
- **LLM credentials are env-configured free-tier keys** (OpenRouter + Gemini), both live-verified working; provider is swappable via `LLM_PROVIDER` env var only, never via code branching that guesses or falls back silently.
- **bcrypt used directly, not via passlib** — see Section 31.
- MVP baseline preserved only via git history (commit `dd92596`); working tree was overwritten in place per explicit user instruction — no parallel "v2" directory, no dead MVP files left behind (`backend/data/` removed entirely once its contents were fully replaced by `backend/db/`).

## 33. Future Development Roadmap

1. Real ERP/WMS/TMS read-only adapters behind explicit authorization.
2. Bounded autonomy policies (configurable thresholds for auto-approval of low-risk recovery options) — not implemented now, deliberately, per governance rules.
3. Paid LLM tier swap (same env-var interface).
4. SCOR-aligned semantic context layer / GraphRAG — only if a concrete use case justifies it.
5. Build out the 7 placeholder frontend pages if/when scoped.

## 34. Current Project Status

**All 10 implementation phases from the master build spec are complete for the core exception-resolution workflow**: real Postgres persistence, real bcrypt+JWT auth, real LangGraph-orchestrated 4-agent pipeline with live LLM calls (OpenRouter + Gemini both verified), deterministic calculation engine, enforced approval governance, full audit trail, Agent Execution Trace UI, and a 29/29-passing test suite. The original MVP's complete hardcoded/fake backend has been fully replaced — verified by direct inspection of every router, by a real end-to-end run against EXC-001 (real shortage calc, real LLM-explained options, real approval → Simulated execution), and by the test suite. Remaining work is explicitly out-of-phase (Section 30), not undiscovered gaps.
