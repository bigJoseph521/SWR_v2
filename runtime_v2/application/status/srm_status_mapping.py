from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Final

from runtime_v2.application.bootstrap.failures import BootstrapFailure, BootstrapStage
from runtime_v2.application.contracts.srm_status_contract import (
    HEALTH_STATUS_HEALTHY,
    HEALTH_STATUS_UNKNOWN,
    HEALTH_STATUS_UNHEALTHY,
    KUBERNETES_TERMINATION_REASON,
    RUNTIME_STATUS_STOPPING,
    SRM_STATUS_SOURCE_UPDATE,
    SWR_ARTIFACT_DIGEST_MISMATCH,
    SWR_ARTIFACT_NOT_FOUND,
    SWR_CONTEXT_FETCH_FAILED,
    SWR_CONTEXT_VALIDATION_FAILED,
    SWR_ENTRYPOINT_INVALID,
    SWR_KUBERNETES_TERMINATION,
    SWR_SDK_COMPATIBILITY_FAILED,
    SWR_SHUTDOWN,
)
from runtime_v2.application.launch.launch_spec import LaunchSpecValidationError
from runtime_v2.domain.errors import (
    RUNTIME_WORKER_REASON_CODES,
    normalize_runtime_reason_code,
)


RUNTIME_CONTEXT_FETCH_FAILURE_REASONS: Final[frozenset[str]] = frozenset(
    {
        "deployment_runtime_context_unreachable",
        "deployment_runtime_context_http_error",
    }
)

RUNTIME_CONTEXT_VALIDATION_FAILURE_REASONS: Final[frozenset[str]] = frozenset(
    {
        "deployment_runtime_context_empty_body",
        "deployment_runtime_context_invalid_json",
        "deployment_runtime_context_missing_identity",
    }
)

RUNTIME_CONTEXT_FAILURE_REASONS: Final[frozenset[str]] = (
    RUNTIME_CONTEXT_FETCH_FAILURE_REASONS | RUNTIME_CONTEXT_VALIDATION_FAILURE_REASONS
)

_SHUTDOWN_UNHEALTHY_SWR_REASONS: Final[frozenset[str]] = frozenset(
    {
        "SWR_ERROR_DETECTED",
        "SWR_UNHEALTHY_EXECUTION_DETECTED",
    }
)

_FAILURE_SHUTDOWN_CANONICAL_REASONS: Final[frozenset[str]] = frozenset(
    {
        "UNHEALTHY_EXECUTION_DETECTED",
    }
)


def is_runtime_context_fetch_failure(exc: Exception) -> bool:
    return (
        isinstance(exc, LaunchSpecValidationError)
        and exc.reason in RUNTIME_CONTEXT_FAILURE_REASONS
    )


def runtime_context_failure_status(exc: LaunchSpecValidationError) -> tuple[str, bool]:
    if exc.reason in RUNTIME_CONTEXT_VALIDATION_FAILURE_REASONS:
        return SWR_CONTEXT_VALIDATION_FAILED, False

    return SWR_CONTEXT_FETCH_FAILED, True


def build_runtime_context_fetch_failure_message(exc: LaunchSpecValidationError) -> str:
    field_errors = dict(exc.field_errors)
    detail = field_errors.get("deployment_runtime_context", "")
    body = field_errors.get("body", "")

    if exc.reason in RUNTIME_CONTEXT_VALIDATION_FAILURE_REASONS:
        opener = f"Deployment runtime-context validation failed ({exc.reason})."
    else:
        opener = f"Deployment runtime-context fetch failed ({exc.reason})."

    parts = [opener]

    if detail:
        parts.append(str(detail))

    if body:
        parts.append(f"response_body={body}")

    missing = [
        key
        for key, code in field_errors.items()
        if key not in {"deployment_runtime_context", "body"}
        and "required_field_missing" in str(code)
    ]

    if missing:
        parts.append(f"missing={','.join(sorted(missing))}")

    return " ".join(parts)


def bootstrap_failure_srm_reason_code(failure: BootstrapFailure) -> str:
    match failure.stage:
        case BootstrapStage.ARTIFACT_FETCH:
            return SWR_ARTIFACT_NOT_FOUND
        case BootstrapStage.ARTIFACT_VERIFY:
            return SWR_ARTIFACT_DIGEST_MISMATCH
        case BootstrapStage.ENTRYPOINT_LOAD:
            return SWR_ENTRYPOINT_INVALID
        case BootstrapStage.SDK_VALIDATE:
            return SWR_SDK_COMPATIBILITY_FAILED
        case _:
            return SWR_ARTIFACT_NOT_FOUND


def build_bootstrap_failure_message(failure: BootstrapFailure) -> str:
    parts = [
        failure.message.strip()
        or f"Bootstrap stage {failure.stage.value} failed ({failure.reason_code})."
    ]

    parts.append(f"stage={failure.stage.value}")
    parts.append(f"reason={failure.reason_code}")

    details = dict(failure.details)
    for key in (
        "entrypoint",
        "entrypoint_spec",
        "artifact_reference",
        "artifact_uri",
        "expected_digest",
        "actual_digest",
    ):
        value = details.get(key)
        if value not in (None, ""):
            parts.append(f"{key}={value}")

    return " ".join(parts)


def shutdown_swr_reason_code(canonical_reason: str) -> str:
    """
    Map worker shutdown reason to SRM metadata.reason_code.

    Example:
        STOP_REQUESTED -> SWR_STOP_REQUESTED
    """
    raw = str(canonical_reason or SWR_SHUTDOWN).strip().upper()

    if raw.startswith("SWR_"):
        return raw

    return f"SWR_{raw}"


def default_shutdown_message(canonical_reason: str) -> str:
    normalized = str(canonical_reason or "").strip().upper()

    messages: dict[str, str] = {
        "STOP_REQUESTED": "Worker shutdown requested.",
        "MANUAL_STOP_REQUESTED": "Worker shutdown complete.",
        "RUNTIME_JOB_COMPLETED": "Runtime job completed.",
        "LOCAL_TERMINATION_OBSERVED": "Local termination observed.",
        "ERROR_DETECTED": "Shutdown after runtime detected failure.",
        "UNHEALTHY_EXECUTION_DETECTED": "Shutdown after unhealthy execution.",
        "CONTROLLED_SHUTDOWN_INITIATED": "Controlled shutdown initiated.",
        KUBERNETES_TERMINATION_REASON: "Worker received Kubernetes SIGTERM.",
    }

    return messages.get(normalized, f"Worker shutdown ({normalized}).")


def resolve_shutdown_report(
    *,
    canonical_reason: str,
    message: str | None,
) -> tuple[str, str]:
    swr_reason = shutdown_swr_reason_code(canonical_reason)
    text = str(message or "").strip() or default_shutdown_message(canonical_reason)
    return swr_reason, text


def shutdown_health_status(swr_reason_code: str) -> str:
    if swr_reason_code in _SHUTDOWN_UNHEALTHY_SWR_REASONS:
        return HEALTH_STATUS_UNHEALTHY

    return HEALTH_STATUS_HEALTHY


def canonical_reason_from_stop_request(reason: str) -> str:
    """
    Map stop request body or SIGTERM reason to canonical worker reason.
    """
    text = str(reason or "").strip()

    if not text:
        return normalize_runtime_reason_code("STOP_REQUESTED")

    upper = text.upper()

    if upper in (
        KUBERNETES_TERMINATION_REASON,
        SWR_KUBERNETES_TERMINATION,
        "SIGTERM",
    ):
        return KUBERNETES_TERMINATION_REASON

    lowered = text.lower()

    if lowered in ("error_detected", "error", "failed"):
        return normalize_runtime_reason_code("ERROR_DETECTED")

    if lowered == "runtime_job_completed":
        return normalize_runtime_reason_code("RUNTIME_JOB_COMPLETED")

    candidate = normalize_runtime_reason_code(text)

    if (
        candidate == "POLICY_VIOLATION"
        and text.upper() not in RUNTIME_WORKER_REASON_CODES
    ):
        return normalize_runtime_reason_code("STOP_REQUESTED")

    return candidate


def is_failure_shutdown(canonical_reason: str) -> bool:
    if canonical_reason in _FAILURE_SHUTDOWN_CANONICAL_REASONS:
        return True

    return shutdown_swr_reason_code(canonical_reason) in _SHUTDOWN_UNHEALTHY_SWR_REASONS


def stopping_status_retryable(canonical_reason: str) -> bool | None:
    if canonical_reason == KUBERNETES_TERMINATION_REASON:
        return False

    return None


def build_srm_status_body(
    *,
    runtime_id: str,
    mode: str,
    owner_resource_id: str,
    local_state: str,
    observed_at: datetime,
    source: str,
    runtime_status: str,
    health_status: str,
    reason_code: str | None = None,
    message: str | None = None,
    retryable: bool | None = None,
    metadata_empty: bool = False,
) -> dict[str, Any]:
    """
    Transport-independent SRM status payload builder.

    This does not perform HTTP. Infrastructure/http sends this body.
    """
    metadata: dict[str, Any] = {}

    if reason_code is not None:
        metadata["reason_code"] = reason_code

    if message is not None:
        metadata["message"] = message

    if retryable is not None:
        metadata["retryable"] = retryable

    body: dict[str, Any] = {
        "runtime_id": runtime_id,
        "mode": mode,
        "owner_resource_id": owner_resource_id,
        "local_state": local_state,
        "runtime_status": runtime_status,
        "runtime_health_status": health_status,
        "observed_at": observed_at.isoformat().replace("+00:00", "Z"),
        "source": source,
    }

    if metadata or not metadata_empty:
        body["metadata"] = metadata

    return body


def build_stopping_status_update_body(
    *,
    runtime_id: str,
    mode: str,
    owner_resource_id: str,
    canonical_reason: str,
    message: str | None = None,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    """
    SRM status JSON for runtime_status=STOPPING.

    Used by HTTP stop response and SRM status report.
    """
    when = observed_at if observed_at is not None else datetime.now(timezone.utc)

    reason_code, resolved_message = resolve_shutdown_report(
        canonical_reason=canonical_reason,
        message=message,
    )

    return build_srm_status_body(
        runtime_id=runtime_id,
        mode=mode,
        owner_resource_id=owner_resource_id,
        local_state=RUNTIME_STATUS_STOPPING,
        observed_at=when,
        source=SRM_STATUS_SOURCE_UPDATE,
        runtime_status=RUNTIME_STATUS_STOPPING,
        health_status=HEALTH_STATUS_UNKNOWN,
        reason_code=reason_code,
        message=resolved_message,
        retryable=stopping_status_retryable(canonical_reason),
    )