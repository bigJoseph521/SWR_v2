#!/usr/bin/env python3
"""Build knowledge graph for runtime/ only (excludes runtime_v2)."""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_PARTS = {".git", "__pycache__", ".venv", "node_modules", ".mypy_cache", ".pytest_cache", "runtime_v2"}
SKIP_EXT = {".pyc", ".pyi"}


def skip(p: Path) -> bool:
    if p.suffix in SKIP_EXT:
        return True
    return any(part in SKIP_PARTS for part in p.parts)


def main() -> None:
    nodes: dict[str, dict] = {}
    edges: list[dict] = []

    def add_node(nid: str, ntype: str, name: str, **props: object) -> None:
        nodes[nid] = {"id": nid, "type": ntype, "name": name, **props}

    def add_edge(src: str, tgt: str, etype: str, confidence: str = "EXTRACTED", **props: object) -> None:
        edges.append({"source": src, "target": tgt, "type": etype, "confidence": confidence, **props})

    runtime_subs: list[str] = []
    for p in sorted((ROOT / "runtime").iterdir()):
        if p.is_dir() and not p.name.startswith("_") and p.name != "__pycache__":
            runtime_subs.append(p.name)
            add_node(f"module:runtime/{p.name}", "Module", f"runtime/{p.name}", path=str(p))
            add_edge("module:runtime", f"module:runtime/{p.name}", "DEPENDS_ON", "EXTRACTED")

    add_node("module:runtime", "Module", "runtime", path="runtime")
    add_node("module:protos", "Module", "protos", path="protos")
    add_node("module:strategy_bundle", "Module", "strategy_bundle", path="strategy_bundle")

    concepts = {
        "worker-lifecycle": "Bootstrap, feeds, strategy execution, stop, SRM status.",
        "launch-spec": "Frozen runtime identity, mode, artifact URI/digest, entrypoint.",
        "bootstrap-pipeline": "Fetch → verify → entrypoint → SDK/mypy validation.",
        "cooperative-shutdown": "SIGTERM + HTTP stop → idempotent worker teardown.",
        "order-intent": "Domain order model; risk gRPC egress and structured logs.",
        "manager-signals": "Lifecycle signals to Strategy Runtime Manager over HTTP.",
        "replay-backtest": "In-process ReplaySdkBridge with simulated clock.",
        "mode-policy": "PAPER/LIVE/BACKTEST capabilities.",
        "strategy-sdk-bridge": "SDK context objects and event mapping.",
    }
    for cid, desc in concepts.items():
        add_node(f"concept:{cid}", "Concept", cid.replace("-", " ").title(), description=desc)

    for cid, desc in [
        ("observability", "Logging, domain events, control-plane envelopes, diagnostics."),
        ("security", "Internal privilege headers for stop HTTP."),
        ("configuration", "Settings, env validation, strategy bundle, SDS context."),
    ]:
        add_node(f"concern:{cid}", "CrossCuttingConcern", cid.title(), description=desc)

    add_node(
        "rationale:readme",
        "DesignRationale",
        "Remove unnecessary files and rearchitect strategy worker runtime",
        source="README.md",
        tag="GOAL",
    )
    add_edge("rationale:readme", "module:runtime", "EXPLAINS", "EXTRACTED")

    add_node(
        "rationale:proto-prefetch",
        "DesignRationale",
        "Load protobuf well-known types before generated *_pb2 (descriptor pool)",
        source="runtime/main.py",
        lines="8-11",
        tag="NOTE",
    )
    add_edge("rationale:proto-prefetch", "module:protos", "EXPLAINS", "EXTRACTED")

    add_node(
        "rationale:risk-oms-unified",
        "DesignRationale",
        "Same messages and RPC for OMS ingress and risk hot-path",
        source="protos/risk_worker.proto",
        lines="35-36",
        tag="NOTE",
    )
    add_edge("rationale:risk-oms-unified", "concept:order-intent", "EXPLAINS", "EXTRACTED")

    tables = []
    for t in tables:
        add_node(f"schema:{t}", "Schema", t)

    resources = {
        "resource:risk-grpc": ("risk_worker OrderIntentService", {"kind": "gRPC", "proto": "protos/risk_worker.proto"}),
        "resource:srm-http": ("SRM HTTP lifecycle", {"kind": "HTTP", "file": "runtime/transport/manager_client.py"}),
        "resource:stop-http": ("POST /internal/v1/stop", {"kind": "HTTP", "file": "runtime/transport/http/stop_control_server.py"}),
        "resource:redis-market": ("Redis market streams", {"kind": "Redis", "file": "runtime/integration/market_data_redis_feed.py"}),
        "resource:redis-portfolio": ("Redis portfolio", {"kind": "Redis", "file": "runtime/integration/portfolio_redis_feed.py"}),
        "resource:sds-http": ("SDS runtime-context", {"kind": "HTTP", "file": "runtime/bootstrap/deployment_runtime_context_bootstrap.py"}),
    }
    for rid, (name, meta) in resources.items():
        add_node(rid, "Resource", name, **meta)
    add_edge("module:protos", "resource:risk-grpc", "DEPENDS_ON", "EXTRACTED")

    key_entities = [
        ("runtime/main.py", "main", "Function", None),
        ("runtime/bootstrap/launch_spec.py", "LaunchSpec", "Type", "launch-spec"),
        ("runtime/application/lifecycle_service.py", "LifecycleService", "Type", "worker-lifecycle"),
        ("runtime/application/worker_app.py", "WorkerApp", "Type", "worker-lifecycle"),
        ("runtime/application/dependency_container.py", "build_dependency_container", "Function", "bootstrap-pipeline"),
        ("runtime/application/cooperative_shutdown.py", "CooperativeShutdownCoordinator", "Type", "cooperative-shutdown"),
        ("runtime/bootstrap/sdk_contract_validator.py", "BootstrapPipeline", "Type", "bootstrap-pipeline"),
        ("runtime/domain/order_intent.py", "OrderIntent", "Type", "order-intent"),
        ("runtime/integration/manager_gateway.py", "ManagerGateway", "Type", "manager-signals"),
        ("runtime/integration/risk_gateway.py", "RiskGateway", "Type", "order-intent"),
        ("runtime/transport/risk_grpc_client.py", "RiskGrpcClient", "Type", "order-intent"),
        ("runtime/transport/risk_grpc_client.py", "build_risk_grpc_client", "Function", "order-intent"),
        ("runtime/bootstrap/replay_sdk_bridge.py", "ReplaySdkBridge", "Type", "replay-backtest"),
        ("runtime/runtime/mode_policy.py", "ModePolicy", "Type", "mode-policy"),
        ("runtime/runtime/sdk_order_intent_submission.py", "safe_submit_sdk_order_intent", "Function", "order-intent"),
        ("runtime/events/event_envelope.py", "LifecycleEventEnvelope", "Type", "manager-signals"),
        ("runtime/domain/enums.py", "WorkerPhase", "Type", "worker-lifecycle"),
        ("runtime/config/settings.py", "Settings", "Type", "configuration"),
    ]
    for path, name, ntype, concept in key_entities:
        mod = path.replace("/", ".").replace(".py", "")
        nid = f"function:{mod}" if path.endswith("main.py") else (
            f"function:{mod}.{name}" if ntype == "Function" else f"type:{mod}.{name}"
        )
        add_node(nid, ntype, name, file=path)
        add_edge("module:runtime", nid, "DEPENDS_ON", "EXTRACTED")
        if concept:
            add_edge(nid, f"concept:{concept}", "DEPENDS_ON", "INFERRED")

    add_edge("type:runtime.application.lifecycle_service.LifecycleService", "concept:worker-lifecycle", "IMPLEMENTS", "INFERRED")
    add_edge("type:runtime.integration.risk_gateway.RiskGateway", "resource:risk-grpc", "DEPLOYS_ON", "EXTRACTED")
    add_edge("type:runtime.transport.risk_grpc_client.RiskGrpcClient", "resource:risk-grpc", "DEPLOYS_ON", "EXTRACTED")
    add_edge("type:runtime.integration.manager_gateway.ManagerGateway", "resource:srm-http", "DEPLOYS_ON", "INFERRED")

    add_edge("concern:observability", "module:runtime/observability", "CROSS_CUTS", "EXTRACTED")
    add_edge("concern:security", "module:runtime/transport", "CROSS_CUTS", "EXTRACTED")
    add_edge("concern:configuration", "module:runtime/config", "CROSS_CUTS", "EXTRACTED")

    surprising = [
        ("type:runtime.integration.risk_gateway.RiskGateway", "resource:risk-grpc",
         "RiskGateway uses risk_worker OrderIntentService", "runtime/integration/risk_gateway.py"),
        ("type:runtime.bootstrap.replay_sdk_bridge.ReplaySdkBridge",
         "function:runtime.runtime.sdk_order_intent_submission.safe_submit_sdk_order_intent",
         "Replay uses same order path as live", "runtime/bootstrap/replay_sdk_bridge.py:40,206"),
        ("function:runtime.transport.risk_grpc_client.build_risk_grpc_client", "resource:risk-grpc",
         "build_risk_grpc_client wraps risk stub", "runtime/transport/risk_grpc_client.py:613"),
        ("type:runtime.application.lifecycle_service.LifecycleService", "resource:redis-market",
         "Lifecycle owns Redis market wiring", "runtime/application/lifecycle_service.py"),
        ("function:runtime.main", "resource:stop-http",
         "main wires SIGTERM + HTTP stop", "runtime/main.py:213-243"),
    ]
    for src, tgt, note, cite in surprising:
        add_edge(src, tgt, "SURPRISING_LINK", "EXTRACTED", note=note, citation=cite)

    runtime_imports: dict[tuple[str, str], int] = defaultdict(int)
    runtime_module_imports: dict[str, int] = defaultdict(int)
    py_count = 0

    for py in sorted(ROOT.rglob("*.py")):
        if skip(py) or not str(py.relative_to(ROOT)).startswith("runtime/"):
            continue
        r = str(py.relative_to(ROOT))
        py_count += 1
        src_sub = r.split("/")[1]
        try:
            tree = ast.parse(py.read_text(encoding="utf-8", errors="replace"), filename=r)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("runtime."):
                parts = node.module.split(".")
                tgt_sub = parts[1] if len(parts) > 1 else "root"
                runtime_imports[(src_sub, tgt_sub)] += 1
                runtime_module_imports[node.module] += 1
                ref = f"module-ref:{node.module}"
                if ref not in nodes:
                    add_node(ref, "Module", node.module, import_target=True)
                src_nid = f"module:runtime/{src_sub}" if src_sub in runtime_subs else "module:runtime"
                add_edge(src_nid, ref, "IMPORTS", "EXTRACTED", source_file=r, line=getattr(node, "lineno", None))

    for (src, tgt), cnt in sorted(runtime_imports.items(), key=lambda x: -x[1])[:20]:
        if src in runtime_subs and tgt in runtime_subs:
            add_edge(f"module:runtime/{src}", f"module:runtime/{tgt}", "IMPORTS", "EXTRACTED", weight=cnt)

    env_pattern = re.compile(r'(?:os\.environ\.get|os\.getenv)\s*\(\s*["\']([A-Z][A-Z0-9_]+)["\']')
    env_vars: set[str] = set()
    for py in (ROOT / "runtime").rglob("*.py"):
        if skip(py):
            continue
        for m in env_pattern.finditer(py.read_text(encoding="utf-8", errors="replace")):
            env_vars.add(m.group(1))
    for ev in sorted(env_vars):
        add_node(f"variable:env.{ev}", "Variable", ev, kind="environment")
        add_edge("concern:configuration", f"variable:env.{ev}", "DEPENDS_ON", "EXTRACTED")

    degree: dict[str, dict[str, int]] = defaultdict(lambda: {"in": 0, "out": 0})
    for e in edges:
        degree[e["source"]]["out"] += 1
        degree[e["target"]]["in"] += 1

    god = []
    for nid, n in nodes.items():
        if n["type"] in ("Concept", "Module", "Type", "Function") and not n.get("import_target"):
            d = degree[nid]
            tot = d["in"] + d["out"]
            if tot > 0:
                god.append({"id": nid, "name": n["name"], "type": n["type"],
                            "in": d["in"], "out": d["out"], "degree": tot})
    god.sort(key=lambda x: -x["degree"])

    n_nodes, n_edges = len(nodes), len(edges)
    graph = {
        "version": "1.1.0",
        "repository": "SWR_v2",
        "scope": "runtime-only",
        "ontology": ["Concept", "Module", "Type", "Function", "Variable", "Schema",
                     "Resource", "DesignRationale", "CrossCuttingConcern"],
        "edge_types": ["DEPENDS_ON", "IMPORTS", "CALLS", "IMPLEMENTS", "EXTENDS",
                       "PERSISTS_TO", "DEPLOYS_ON", "EXPLAINS", "CROSS_CUTS", "SURPRISING_LINK"],
        "stats": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "scope": "runtime-only (runtime_v2 excluded)",
            "node_count": n_nodes,
            "edge_count": n_edges,
            "avg_degree": round(2 * n_edges / n_nodes, 2) if n_nodes else 0,
            "python_files_scanned": py_count,
            "top_runtime_imports": sorted(runtime_module_imports.items(), key=lambda x: -x[1])[:12],
            "god_nodes": god[:8],
        },
        "nodes": list(nodes.values()),
        "edges": edges,
    }

    out = ROOT / "graph.json"
    out.write_text(json.dumps(graph, indent=2), encoding="utf-8")
    print(f"Wrote {out}: {n_nodes} nodes, {n_edges} edges")

    embed = ROOT / "scripts" / "embed_graph_data.py"
    subprocess.run([sys.executable, str(embed)], check=True)


if __name__ == "__main__":
    main()
