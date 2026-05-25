from __future__ import annotations
from enum import StrEnum
from typing import Final

from runtime_v2.application.security.internal_privilege import InternalPrivilege
# ============================================================================
# Worker-owned canonical internal route IDs
# Keep the IDs for traceability, tests, and shared naming.
# Do not keep HTTP path literals here if manager/worker communication is gRPC.
# ============================================================================


class WorkerRouteId(StrEnum):
    CREATE = "ROUTE-WORKER-CREATE"
    STOP = "ROUTE-WORKER-STOP"

    # Reserved / future-plan IDs
    PAUSE = "ROUTE-WORKER-PAUSE"
    RESUME = "ROUTE-WORKER-RESUME"

    HEALTH_LIVE = "ROUTE-WORKER-HEALTH-LIVE"
    HEALTH_READY = "ROUTE-WORKER-HEALTH-READY"


WORKER_ROUTE_REQUIRED_PRIVILEGE: Final[
    dict[WorkerRouteId, InternalPrivilege | None]
] = {
    WorkerRouteId.CREATE: InternalPrivilege.RUNTIME_SUBSTRATE,
    WorkerRouteId.STOP: InternalPrivilege.RUNTIME_CONTROL,
    WorkerRouteId.PAUSE: InternalPrivilege.RUNTIME_CONTROL,
    WorkerRouteId.RESUME: InternalPrivilege.RUNTIME_CONTROL,
    WorkerRouteId.HEALTH_LIVE: None,
    WorkerRouteId.HEALTH_READY: None,
}