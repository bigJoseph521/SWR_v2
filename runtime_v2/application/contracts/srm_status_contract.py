from __future__ import annotations

from typing import Final


# ============================================================================
# SWR reason codes reported to Strategy Runtime Manager
# ============================================================================

SWR_ENV_VALIDATION_FAILED: Final[str] = "SWR_ENV_VALIDATION_FAILED"
SWR_CONTEXT_FETCH_FAILED: Final[str] = "SWR_CONTEXT_FETCH_FAILED"
SWR_CONTEXT_VALIDATION_FAILED: Final[str] = "SWR_CONTEXT_VALIDATION_FAILED"
SWR_ARTIFACT_NOT_FOUND: Final[str] = "SWR_ARTIFACT_NOT_FOUND"
SWR_ENTRYPOINT_INVALID: Final[str] = "SWR_ENTRYPOINT_INVALID"
SWR_ARTIFACT_DIGEST_MISMATCH: Final[str] = "SWR_ARTIFACT_DIGEST_MISMATCH"
SWR_SDK_COMPATIBILITY_FAILED: Final[str] = "SWR_SDK_COMPATIBILITY_FAILED"

SWR_STOP_REQUESTED: Final[str] = "SWR_STOP_REQUESTED"
SWR_MANUAL_STOP_REQUESTED: Final[str] = "SWR_MANUAL_STOP_REQUESTED"
SWR_RUNTIME_JOB_COMPLETED: Final[str] = "SWR_RUNTIME_JOB_COMPLETED"
SWR_ERROR_DETECTED: Final[str] = "SWR_ERROR_DETECTED"
SWR_UNHEALTHY_EXECUTION_DETECTED: Final[str] = "SWR_UNHEALTHY_EXECUTION_DETECTED"
SWR_CONTROLLED_SHUTDOWN_INITIATED: Final[str] = "SWR_CONTROLLED_SHUTDOWN_INITIATED"
SWR_KUBERNETES_TERMINATION: Final[str] = "SWR_KUBERNETES_TERMINATION"
SWR_SHUTDOWN: Final[str] = "SWR_SHUTDOWN"


# ============================================================================
# Runtime status values reported to Strategy Runtime Manager
# ============================================================================

RUNTIME_STATUS_STARTING: Final[str] = "STARTING"
RUNTIME_STATUS_RUNNING: Final[str] = "RUNNING"
RUNTIME_STATUS_STOPPING: Final[str] = "STOPPING"
RUNTIME_STATUS_STOPPED: Final[str] = "STOPPED"
RUNTIME_STATUS_FAILED: Final[str] = "FAILED"
RUNTIME_STATUS_STARTUP_FAILED: Final[str] = "STARTUP_FAILED"


# ============================================================================
# Runtime health status values reported to Strategy Runtime Manager
# ============================================================================

HEALTH_STATUS_UNKNOWN: Final[str] = "UNKNOWN"
HEALTH_STATUS_HEALTHY: Final[str] = "HEALTHY"
HEALTH_STATUS_UNHEALTHY: Final[str] = "UNHEALTHY"


# ============================================================================
# Status signal source values
# ============================================================================

SRM_STATUS_SOURCE_HEARTBEAT: Final[str] = "HEARTBEAT"
SRM_STATUS_SOURCE_UPDATE: Final[str] = "UPDATE"


# ============================================================================
# Canonical local worker reason values
# ============================================================================

KUBERNETES_TERMINATION_REASON: Final[str] = "KUBERNETES_TERMINATION"