from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StopWorkerCommand:
    """
    Application command to stop this worker process.

    Used by HTTP ``POST /internal/v1/stop`` and Kubernetes SIGTERM — not gRPC.
    """

    runtime_id: str
    reason: str
