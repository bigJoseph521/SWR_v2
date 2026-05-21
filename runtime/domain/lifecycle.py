from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Final

from runtime.domain.errors import InvalidWorkerTransitionError

class RuntimePhase(StrEnum):
    INITIALIZING = "INITIALIZING"
    READY = "READY"
    RUNNING = "RUNNING"
    DEGRADED = "DEGRADED"
    STOPPING = "STOPPING"
    STOPPED = "STOPPED"
    FAILED = "FAILED"
    COMPLETED = "COMPLETED"

def _require_aware_utc(dt: datetime, field_name: str) -> datetime:
    if dt.tzinfo is None or dt.tzinfo.utcoffset(dt) is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return dt.astimezone(timezone.utc)


def _serialize_datetime(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True, slots=True)
class RuntimeStateSnapshot:
    identity: WorkerIdentity
    phase: WorkerPhase
    reason_code: str | None
    created_at: datetime
    updated_at: datetime
    last_heartbeat_at: datetime | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "created_at", _require_aware_utc(self.created_at, "created_at")
        )
        object.__setattr__(
            self, "updated_at", _require_aware_utc(self.updated_at, "updated_at")
        )

        if self.last_heartbeat_at is not None:
            object.__setattr__(
                self,
                "last_heartbeat_at",
                _require_aware_utc(self.last_heartbeat_at, "last_heartbeat_at"),
            )

        if self.updated_at < self.created_at:
            raise ValueError("updated_at must be greater than or equal to created_at")

        if self.reason_code is not None:
            normalized = self.reason_code.strip().upper()
            if not normalized:
                raise ValueError("reason_code must not be blank when provided")
            object.__setattr__(self, "reason_code", normalized)

    def to_dict(self) -> dict[str, Any]:
        return {
            "identity": self.identity.to_dict(),
            "phase": self.phase.value,
            "reason_code": self.reason_code,
            "created_at": _serialize_datetime(self.created_at),
            "updated_at": _serialize_datetime(self.updated_at),
            "last_heartbeat_at": _serialize_datetime(self.last_heartbeat_at),
        }

class CanonicalRuntimeState(StrEnum):
    DRAFT = "DRAFT"
    QUEUED = "QUEUED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    DEGRADED = "DEGRADED"
    STOPPING = "STOPPING"
    STOPPED = "STOPPED"
    FAILED = "FAILED"
    PAUSING = "PAUSING"
    PAUSED = "PAUSED"


class CanonicalRuntimeReason(StrEnum):
    LAUNCH_FAILED = "LAUNCH_FAILED"
    HEARTBEAT_TIMEOUT = "HEARTBEAT_TIMEOUT"
    STOP_REQUESTED = "STOP_REQUESTED"


@dataclass(frozen=True, slots=True)
class RuntimeStatus:
    local_phase: RuntimePhase
    canonical_state: CanonicalRuntimeState | None = None
    reason_code: CanonicalRuntimeReason | None = None

    def with_local_phase(self, phase: RuntimePhase) -> "RuntimeStatus":
        validate_transition(self.local_phase, phase)
        return replace(self, local_phase=phase)

    def with_canonical_state(
        self,
        state: CanonicalRuntimeState,
        reason_code: CanonicalRuntimeReason | None = None,
    ) -> "RuntimeStatus":
        validate_state_reason_pair(state, reason_code)
        return replace(self, canonical_state=state, reason_code=reason_code)


ALLOWED_PHASE_TRANSITIONS: Final[dict[RuntimePhase, frozenset[RuntimePhase]]] = {
    RuntimePhase.INITIALIZING: frozenset(
        {
            RuntimePhase.READY,
            RuntimePhase.RUNNING,
            RuntimePhase.FAILED,
            RuntimePhase.STOPPING,
        }
    ),
    RuntimePhase.READY: frozenset(
        {
            RuntimePhase.RUNNING,
            RuntimePhase.STOPPING,
            RuntimePhase.FAILED,
        }
    ),
    RuntimePhase.RUNNING: frozenset(
        {
            RuntimePhase.DEGRADED,
            RuntimePhase.STOPPING,
            RuntimePhase.FAILED,
        }
    ),
    RuntimePhase.DEGRADED: frozenset(
        {
            RuntimePhase.RUNNING,
            RuntimePhase.STOPPING,
            RuntimePhase.FAILED,
        }
    ),
    RuntimePhase.STOPPING: frozenset(
        {RuntimePhase.STOPPED, RuntimePhase.FAILED, RuntimePhase.COMPLETED}
    ),
    RuntimePhase.STOPPED: frozenset(),
    RuntimePhase.COMPLETED: frozenset(),
    RuntimePhase.FAILED: frozenset(),
}


TERMINAL_PHASES: Final[frozenset[RuntimePhase]] = frozenset(
    {RuntimePhase.STOPPED, RuntimePhase.COMPLETED, RuntimePhase.FAILED}
)

TERMINAL_LOCAL_PHASES: Final[frozenset[RuntimePhase]] = TERMINAL_PHASES

LOCAL_TO_DEFAULT_CANONICAL_STATE: Final[dict[RuntimePhase, CanonicalRuntimeState]] = {
    RuntimePhase.INITIALIZING: CanonicalRuntimeState.STARTING,
    RuntimePhase.READY: CanonicalRuntimeState.STARTING,
    RuntimePhase.RUNNING: CanonicalRuntimeState.RUNNING,
    RuntimePhase.DEGRADED: CanonicalRuntimeState.DEGRADED,
    RuntimePhase.STOPPING: CanonicalRuntimeState.STOPPING,
    RuntimePhase.STOPPED: CanonicalRuntimeState.STOPPED,
    RuntimePhase.COMPLETED: CanonicalRuntimeState.STOPPED,
    RuntimePhase.FAILED: CanonicalRuntimeState.FAILED,
}

TERMINAL_CANONICAL_STATES: Final[frozenset[CanonicalRuntimeState]] = frozenset(
    {CanonicalRuntimeState.STOPPED, CanonicalRuntimeState.FAILED}
)

VALID_STATE_REASONS: Final[
    dict[CanonicalRuntimeState, frozenset[CanonicalRuntimeReason]]
] = {
    CanonicalRuntimeState.FAILED: frozenset(
        {CanonicalRuntimeReason.LAUNCH_FAILED, CanonicalRuntimeReason.HEARTBEAT_TIMEOUT}
    ),
    CanonicalRuntimeState.STOPPING: frozenset({CanonicalRuntimeReason.STOP_REQUESTED}),
}

CANONICAL_RUNTIME_STATES: Final[frozenset[str]] = frozenset(
    state.value for state in CanonicalRuntimeState
)
CANONICAL_RUNTIME_REASONS: Final[frozenset[str]] = frozenset(
    reason.value for reason in CanonicalRuntimeReason
)


def is_terminal_phase(phase: RuntimePhase) -> bool:
    return phase in TERMINAL_PHASES


def is_terminal_local_phase(phase: RuntimePhase) -> bool:
    return is_terminal_phase(phase)


def can_transition(from_phase: RuntimePhase, to_phase: RuntimePhase) -> bool:
    if from_phase == to_phase:
        return False
    if is_terminal_phase(from_phase):
        return False
    return to_phase in ALLOWED_PHASE_TRANSITIONS[from_phase]


def validate_transition(from_phase: RuntimePhase, to_phase: RuntimePhase) -> None:
    if from_phase == to_phase:
        raise InvalidWorkerTransitionError(
            from_phase=from_phase.value,
            to_phase=to_phase.value,
            reason="self_transition_not_allowed",
        )

    if is_terminal_phase(from_phase):
        raise InvalidWorkerTransitionError(
            from_phase=from_phase.value,
            to_phase=to_phase.value,
            reason="terminal_phase_resurrection_not_allowed",
        )

    if to_phase not in ALLOWED_PHASE_TRANSITIONS[from_phase]:
        raise InvalidWorkerTransitionError(
            from_phase=from_phase.value,
            to_phase=to_phase.value,
            reason="transition_edge_not_allowed",
        )


def to_default_canonical_state(local_phase: RuntimePhase) -> CanonicalRuntimeState:
    return LOCAL_TO_DEFAULT_CANONICAL_STATE[local_phase]


def is_terminal_canonical_state(state: CanonicalRuntimeState) -> bool:
    return state in TERMINAL_CANONICAL_STATES


def is_canonical_runtime_state(value: str) -> bool:
    return value in CANONICAL_RUNTIME_STATES


def is_canonical_runtime_reason(value: str) -> bool:
    return value in CANONICAL_RUNTIME_REASONS


def require_canonical_runtime_state(value: str) -> str:
    if value not in CANONICAL_RUNTIME_STATES:
        raise ValueError(f"Non-canonical runtime state: {value}")
    return value


def require_canonical_runtime_reason(value: str) -> str:
    if value not in CANONICAL_RUNTIME_REASONS:
        raise ValueError(f"Non-canonical runtime reason: {value}")
    return value


def validate_state_reason_pair(
    state: CanonicalRuntimeState,
    reason: CanonicalRuntimeReason | None,
) -> None:
    allowed = VALID_STATE_REASONS.get(state)

    if allowed is None:
        if reason is not None:
            raise ValueError(
                f"Reason {reason.value} is not allowed for runtime state {state.value}"
            )
        return

    if reason is None:
        raise ValueError(f"Runtime state {state.value} requires a canonical reason")

    if reason not in allowed:
        raise ValueError(
            f"Reason {reason.value} is not allowed for runtime state {state.value}"
        )


def build_runtime_status(
    local_phase: RuntimePhase,
    *,
    canonical_state: CanonicalRuntimeState | None = None,
    reason_code: CanonicalRuntimeReason | None = None,
) -> RuntimeStatus:
    if canonical_state is not None:
        validate_state_reason_pair(canonical_state, reason_code)
    elif reason_code is not None:
        raise ValueError("reason_code cannot be set without canonical_state")

    return RuntimeStatus(
        local_phase=local_phase,
        canonical_state=canonical_state,
        reason_code=reason_code,
    )
