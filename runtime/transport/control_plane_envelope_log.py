"""
Worker→runtime-manager observability JSON shape for stdout logging.

Stdout uses one event envelope: top-level ``event_id``, ``event_name``, ``event_version``,
``producer``, ``occurred_at``, identity fields, plus a nested ``payload``.

Lifecycle signals and heartbeats go to SRM over HTTP (``transport.heartbeat``,
``transport.lifecycle_signal``). Stop is cooperative via HTTP ``POST /internal/v1/stop``
or SIGTERM — not gRPC.
"""

from __future__ import annotations

import json
import sys
import threading
from datetime import datetime, timezone
from typing import Any, Mapping

_CONTROL_PLANE_LOG_LOCK = threading.Lock()

BANNER_WR_TO_RM = "-----------------From WR to RM-------------"
BANNER_WR_TO_RM_HTTP = "-----------------From WR to RM (HTTP)-------------"


def write_control_plane_envelope(*, banner: str, message: Mapping[str, Any]) -> None:
    """Print one event-envelope-shaped JSON line to stdout (command window)."""
    now_text = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    payload_line = json.dumps(
        message, separators=(",", ":"), ensure_ascii=True, default=str
    )
    _block = f"{banner}\n{now_text}: {payload_line}\n"
    with _CONTROL_PLANE_LOG_LOCK:
        sys.stdout.write(_block)
        sys.stdout.flush()


def build_control_envelope_message(
    *,
    event_id: str,
    event_name: str,
    occurred_at: datetime,
    identity: Mapping[str, Any],
    payload: Mapping[str, Any],
    producer: str = "strategy-worker-runtime",
    event_version: int = 1,
) -> dict[str, Any]:
    occurred_iso = (
        occurred_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    )
    return {
        "event_id": event_id,
        "event_name": event_name,
        "event_version": event_version,
        "producer": producer,
        "occurred_at": occurred_iso,
        "correlation_id": str(identity.get("correlation_id") or ""),
        "causation_id": str(identity.get("causation_id") or ""),
        "tenant_id": str(identity.get("tenant_id") or ""),
        "account_id": str(identity.get("account_id") or ""),
        "runtime_id": str(identity.get("runtime_id") or ""),
        "worker_identity": str(identity.get("worker_identity") or ""),
        "launch_attempt": int(identity.get("launch_attempt") or 1),
        "strategy_version_id": str(identity.get("strategy_version_id") or ""),
        "payload": dict(payload),
    }
