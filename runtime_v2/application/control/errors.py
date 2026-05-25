from __future__ import annotations


class WorkerStopTargetMismatchError(ValueError):
    """Stop command ``runtime_id`` does not match this worker process."""