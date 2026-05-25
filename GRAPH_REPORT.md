# SWR_v2 Knowledge Graph Report

**Scope:** `runtime/` only — **`runtime_v2` excluded** per analysis directive.  
**Generated:** 2026-05-22 (UTC)  
**Artifacts:** [`graph.json`](graph.json) · [`graph.data.js`](graph.data.js) · [`graph.html`](graph.html)  
**Regenerate:** `python3 scripts/build_graph.py`

| Metric | Value |
|--------|-------|
| Nodes | 166 |
| Edges | 355 |
| Avg degree | 4.28 |
| Python files scanned | 129 |

---

## Executive Summary

The strategy worker runtime is a **single-package Python system** (`runtime/`) with a clear production entry at `runtime/main.py`. Its backbone is **worker lifecycle orchestration** (~1685 lines in `LifecycleService`), fed by a **bootstrap pipeline** (artifact fetch → verify → SDK validation) and gated by **`LaunchSpec`** + **`runtime.domain.errors`**.

External integration uses **HTTP** for manager lifecycle (SRM) and stop control, **gRPC** (`risk_worker.proto`) for order egress, and **Redis** for live market/portfolio feeds. Persistence is **SQLite** with eight tables mirrored in `runtime/persistence/schema.py`.

---

## God Nodes (Top 5 by Graph Degree)

| Rank | Node | Type | In | Out | Total | Entry-point role |
|------|------|------|----|-----|-------|------------------|
| 1 | `module:runtime/application` | Module | 2 | 70 | **72** | `main`, `WorkerApp`, `LifecycleService`, shutdown, DI |
| 2 | `module:runtime/bootstrap` | Module | 3 | 66 | **69** | Launch spec, artifacts, replay bridge, SRM reports |
| 3 | `module:runtime` | Module | 1 | 46 | **47** | Package root + `main.py` |
| 4 | `module:runtime/integration` | Module | 5 | 17 | **22** | Gateways, Redis feeds, clocks |
| 5 | `module:runtime/strategy_contract` | Module | 3 | 19 | **22** | SDK context surfaces for strategies |

**Concept-level hubs:** `concept:worker-lifecycle`, `concept:launch-spec`, `concept:order-intent`.

**Most-imported modules (AST, `runtime.*` only):**

| Module | Imports |
|--------|---------|
| `runtime.domain.errors` | 20 |
| `runtime.domain.enums` | 15 |
| `runtime.bootstrap.launch_spec` | 14 |
| `runtime.bootstrap.failures` | 8 |
| `runtime.domain.worker_identity` | 7 |

---

## Top 10 Surprising Connections

Cross-domain edges within `runtime/` only. Citations verified in source.

| # | Source → Target | Note | Citation | Confidence |
|---|-----------------|------|----------|------------|
| 1 | `OmsGateway` → `risk-grpc` | OMS egress imports `risk_grpc_client`, not a separate OMS proto | `runtime/integration/oms_gateway.py:13-17` | EXTRACTED |
| 2 | `build_oms_grpc_client` → `risk-grpc` | Name says OMS; builds `OrderIntentServiceStub` from `risk_worker` | `runtime/transport/risk_grpc_client.py:613` | EXTRACTED |
| 3 | `ReplaySdkBridge` → `safe_submit_sdk_order_intent` | Backtest uses live order submission path | `runtime/bootstrap/replay_sdk_bridge.py:40,206` | EXTRACTED |
| 4 | `risk_worker.proto` → OMS + risk unified | Proto comment: same RPC for OMS ingress and risk hot-path | `protos/risk_worker.proto:35-36` | EXTRACTED |
| 5 | `LifecycleService` → `redis-market` | Megamodule owns feed wiring, not a standalone feed service | `lifecycle_service.py` + `market_data_redis_feed.py` | INFERRED |
| 6 | `ManagerGateway` → `srm-http` | Lifecycle via HTTP client, not manager gRPC | `runtime/integration/manager_gateway.py` | INFERRED |
| 7 | `main` → `stop-http` + SIGTERM | K8s signal and optional HTTP stop share `CooperativeShutdownCoordinator` | `runtime/main.py:213-243` | EXTRACTED |
| 8 | SDS HTTP → settings bootstrap | Deployment runtime-context fetched before full `Settings` | `deployment_runtime_context_bootstrap.py` | INFERRED |
| 9 | `OrderIntent` → `order_intent_journal` | Domain type journaled in SQLite (column evolution in migrations 008–018) | `schema.py:160-165`, migrations | INFERRED |
| 10 | `config` ↔ `bootstrap` import cycle | Package-level cycle: settings ↔ launch spec ↔ integration | See tensions §1 | EXTRACTED |

---

## Architectural Tensions & Remediation

### 1. Submodule import cycles (high)

Eight directed cycles detected among `runtime/` subpackages, including:

- `config` → `bootstrap` → `config`
- `integration` → `runtime` → `integration`
- `bootstrap` → `integration` → `runtime` → `bootstrap`
- `config` → `bootstrap` → `integration` → `transport` → `application` → `config`

**Hint:** Introduce port interfaces in `domain/` or a thin `contracts/` package; ban `application` imports from `config`.

### 2. God class: `LifecycleService` (high)

- **Observation:** 1685 lines; imports bootstrap, integration, transport, persistence, observability.
- **Hint:** Extract `MarketDataFeedPort`, `PortfolioFeedPort`, `BootstrapOrchestrator`; keep lifecycle as coordinator only.

### 3. OMS / risk naming mismatch (medium)

- **Observation:** `OmsGateway`, `build_oms_grpc_client`, `OmsGrpcClient` all use `risk_worker` proto.
- **Hint:** Rename to `RiskOrderIntentClient` or document alias in ADR (`rationale:risk-oms-unified`).

### 4. Schema drift surface (medium)

- **Observation:** `order_intent_journal` evolved across 11 migrations; ORM documents DDL sources at `schema.py:160-165`.
- **Hint:** Graph query `PERSISTS_TO` after each migration; add contract test vs `OrderIntent` domain model.

### 5. Rate-limiting absent (info)

- No rate-limiting nodes or imports in `runtime/` — not a current concern of this codebase.

---

## Relational Schema Subgraph

```
worker_instances (PK: runtime_id)
├── worker_launch_attempts
├── worker_heartbeat_observations
├── worker_events (PK: event_id)
└── worker_diagnostics

runtime_state_journal
order_intent_journal
schema_migrations
```

ORM: `runtime/persistence/schema.py` · Migrator: `runtime/persistence/migrations.py`

---

## Cross-Cutting Concerns

| Concern | Primary modules |
|---------|-----------------|
| **Observability** | `runtime/observability/*`, `transport/control_plane_envelope_log.py` |
| **Security** | `transport/internal/auth.py`, `domain/enums.InternalPrivilege` |
| **Configuration** | `config/settings.py`, `bootstrap/minimal_env_validation.py`, env vars in graph |

---

## Production Entry Flow

```
runtime/main.py
  → minimal_env_validation
  → load_settings (SDS context)
  → build_dependency_container
  → CooperativeShutdownCoordinator + optional StopControlHttpServer
  → WorkerApp.run()
      → LifecycleService.run()
```

---

## Suggested Graph Queries

| Question | Traversal |
|----------|-----------|
| What breaks if we rename `order_intent_journal`? | `schema:order_intent_journal` ← `PERSISTS_TO` ← `OrderIntent` / `RuntimeJournalSink` |
| How do orders reach risk? | `OrderIntent` → `OmsGateway` → `OmsGrpcClient` → `resource:risk-grpc` |
| Where is replay vs live shared? | `ReplaySdkBridge` → `safe_submit_sdk_order_intent` (`SURPRISING_LINK`) |
| What modules does `application` depend on? | `module:runtime/application` → `IMPORTS` → * (70 outbound edges) |
| Which env vars affect bootstrap? | `concern:configuration` → `variable:env.*` |

---

## Orphan Rationale

| Item | Status |
|------|--------|
| `# WHY:` / `# HACK:` in Python | **0 found** in `runtime/` |
| `rationale:readme` | Active |
| `rationale:proto-prefetch` | Active (`main.py:8-11`) |
| `rationale:risk-oms-unified` | Active (`risk_worker.proto:35-36`) |
| Deleted manager/replay/OMS protos (git) | **Orphan** if `.pyi`/`.pyc` remain under `protos/generated/` |

---

## CHANGELOG (structural drift)

### v1.1.0 — 2026-05-22 (runtime-only rebuild)

| Change | Previous (v1.0.0, incl. runtime_v2) | Current |
|--------|-------------------------------------|---------|
| **Scope** | `runtime` + `runtime_v2` | **`runtime/` only** |
| **Nodes** | 87 | **166** (+79 module-ref + env nodes) |
| **Edges** | 201 | **355** (+154 AST `IMPORTS`) |
| **God node #1** | `module:runtime` (133°) | `module:runtime/application` (72°) |
| **Removed** | 19 `runtime_v2` files, 89 v2→runtime edges | — |
| **New tensions** | v2 shadowing, missing `mode_policy` | **8 submodule import cycles** in `runtime/` |
| **Avg degree** | ~4.6 | **4.28** (slightly lower — more granular nodes) |

**Interpretation:** Excluding `runtime_v2` removes migration noise and surfaces the **real production graph**: `application` + `bootstrap` as dual hubs, with concrete import cycles inside legacy package boundaries.

---

## Confidence Legend

- **EXTRACTED** — AST import, DDL, proto, or explicit file reference
- **INFERRED** — naming, structure, behavioral similarity
- **AMBIGUOUS** — multiple targets; none flagged in runtime-only scope

---

## Maintenance

```bash
# After code or migration changes:
python3 scripts/build_graph.py   # writes graph.json + graph.data.js

# View (no server required):
open graph.html
```

Do not include `runtime_v2/` in future extractions unless scope changes.
