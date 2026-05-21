from __future__ import annotations
from enum import StrEnum
from typing import Final
# ============================================================================
# Manager-owned lifecycle facts
# Worker may reference them, but does not own them.
# ============================================================================


class RuntimeLifecycleEventId(StrEnum):
    STARTED = "EVT-RUNTIME-STARTED"
    DEGRADED = "EVT-RUNTIME-DEGRADED"
    FAILED = "EVT-RUNTIME-FAILED"


class RuntimeLifecycleEventName(StrEnum):
    STARTED = "runtime.started"
    DEGRADED = "runtime.degraded"
    FAILED = "runtime.failed"


RUNTIME_LIFECYCLE_EVENT_ID_TO_NAME: Final[
    dict[RuntimeLifecycleEventId, RuntimeLifecycleEventName]
] = {
    RuntimeLifecycleEventId.STARTED: RuntimeLifecycleEventName.STARTED,
    RuntimeLifecycleEventId.DEGRADED: RuntimeLifecycleEventName.DEGRADED,
    RuntimeLifecycleEventId.FAILED: RuntimeLifecycleEventName.FAILED,
}