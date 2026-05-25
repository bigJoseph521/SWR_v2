from __future__ import annotations

KUBERNETES_TERMINATION_REASON = "KUBERNETES_SIGTERM"
HTTP_STOP_REQUESTED_REASON = "HTTP_STOP_REQUESTED"

class StopAlreadyInProgress(RuntimeError):
    """Stop request received while shutdown is already in progress."""


class WorkerAlreadyStopped(RuntimeError):
    """Stop request received after worker shutdown completed."""