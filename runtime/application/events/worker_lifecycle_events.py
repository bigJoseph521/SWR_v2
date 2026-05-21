from __future__ import annotations
from enum import StrEnum
from typing import Final

# ============================================================================
# Worker-origin lifecycle signals
# These are execution-plane facts emitted by the worker.
# ============================================================================


class WorkerEventId(StrEnum):
    LAUNCH_SUCCEEDED = "EVT-WORKER-LAUNCH-SUCCEEDED"
    LAUNCH_FAILED = "EVT-WORKER-LAUNCH-FAILED"
    HEARTBEAT = "EVT-WORKER-HEARTBEAT"


class WorkerEventName(StrEnum):
    LAUNCH_SUCCEEDED = "runtime.launch_succeeded"
    LAUNCH_FAILED = "runtime.launch_failed"
    HEARTBEAT = "runtime.heartbeat"


WORKER_EVENT_ID_TO_NAME: Final[dict[WorkerEventId, WorkerEventName]] = {
    WorkerEventId.LAUNCH_SUCCEEDED: WorkerEventName.LAUNCH_SUCCEEDED,
    WorkerEventId.LAUNCH_FAILED: WorkerEventName.LAUNCH_FAILED,
    WorkerEventId.HEARTBEAT: WorkerEventName.HEARTBEAT,
}