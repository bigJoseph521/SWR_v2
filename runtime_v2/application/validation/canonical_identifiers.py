from __future__ import annotations
from typing import Final
from runtime_v2.domain.entity import RuntimeMode
from runtime_v2.application.security.internal_privilege import InternalPrivilege
from runtime_v2.application.events.worker_lifecycle_events import WorkerEventId, WorkerEventName
from runtime_v2.application.events.runtime_manager_events import RuntimeLifecycleEventId, RuntimeLifecycleEventName

# ============================================================================
# Optional grouped canonical sets for validation/linting
# ============================================================================

CANONICAL_WORKER_MODES: Final[frozenset[str]] = frozenset(
    item.value for item in RuntimeMode
)

CANONICAL_INTERNAL_PRIVILEGES: Final[frozenset[str]] = frozenset(
    item.value for item in InternalPrivilege
)

CANONICAL_EVENT_IDS: Final[frozenset[str]] = frozenset(
    [item.value for item in WorkerEventId]
    + [item.value for item in RuntimeLifecycleEventId]
)

CANONICAL_EVENT_NAMES: Final[frozenset[str]] = frozenset(
    [item.value for item in WorkerEventName]
    + [item.value for item in RuntimeLifecycleEventName]
)

ALL_CANONICAL_IDENTIFIER_VALUES: Final[frozenset[str]] = frozenset().union(
    CANONICAL_WORKER_MODES,
    CANONICAL_INTERNAL_PRIVILEGES,
    CANONICAL_EVENT_IDS,
    CANONICAL_EVENT_NAMES,
)
