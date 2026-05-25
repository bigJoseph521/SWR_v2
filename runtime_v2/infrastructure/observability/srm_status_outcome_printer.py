from __future__ import annotations

import json

from runtime_v2.application.bootstrap.failures import BootstrapFailure
from runtime_v2.application.contracts.srm_status_contract import (
    HEALTH_STATUS_HEALTHY,
    RUNTIME_STATUS_RUNNING,
)
from runtime_v2.application.launch.launch_spec import LaunchSpecValidationError
from runtime_v2.application.status.srm_status_mapping import (
    bootstrap_failure_srm_reason_code,
    build_bootstrap_failure_message,
    build_runtime_context_fetch_failure_message,
    runtime_context_failure_status,
)


def print_shutdown_status_outcome(
    *,
    runtime_status: str,
    reason_code: str,
    message: str,
    srm_response: dict[str, object] | None,
) -> None:
    payload: dict[str, object] = {
        "event_name": "worker_shutdown_status",
        "runtime_status": runtime_status,
        "reason_code": reason_code,
        "message": message,
    }

    if srm_response is not None:
        payload["srm_status_report"] = srm_response

    _print_json(payload)


def print_bootstrap_success_outcome(
    *,
    srm_response: dict[str, object] | None,
) -> None:
    payload: dict[str, object] = {
        "event_name": "worker_bootstrap_succeeded",
        "runtime_status": RUNTIME_STATUS_RUNNING,
        "health_status": HEALTH_STATUS_HEALTHY,
    }

    if srm_response is not None:
        payload["srm_status_report"] = srm_response

    _print_json(payload)


def print_bootstrap_failure_outcome(
    failure: BootstrapFailure,
    *,
    srm_response: dict[str, object] | None,
) -> None:
    payload: dict[str, object] = {
        "event_name": "worker_bootstrap_failed",
        "stage": failure.stage.value,
        "reason": failure.reason_code,
        "message": build_bootstrap_failure_message(failure),
        "reason_code": bootstrap_failure_srm_reason_code(failure),
        "retryable": False,
    }

    if srm_response is not None:
        payload["srm_status_report"] = srm_response

    _print_json(payload)


def print_minimal_env_validation_outcome(
    *,
    valid: bool,
    message: str,
    field_errors: dict[str, str],
    srm_response: dict[str, object] | None,
) -> None:
    payload: dict[str, object] = {
        "event_name": "worker_minimal_env_validation",
        "valid": valid,
        "message": message,
        "field_errors": dict(field_errors),
    }

    if srm_response is not None:
        payload["srm_status_report"] = srm_response

    _print_json(payload)


def print_runtime_context_fetch_failure_outcome(
    exc: LaunchSpecValidationError,
    *,
    srm_response: dict[str, object] | None,
) -> None:
    reason_code, retryable = runtime_context_failure_status(exc)

    payload: dict[str, object] = {
        "event_name": "worker_runtime_context_fetch_failed",
        "reason": exc.reason,
        "message": build_runtime_context_fetch_failure_message(exc),
        "field_errors": dict(exc.field_errors),
        "reason_code": reason_code,
        "retryable": retryable,
    }

    if srm_response is not None:
        payload["srm_status_report"] = srm_response

    _print_json(payload)


def _print_json(payload: dict[str, object]) -> None:
    print(
        json.dumps(
            payload,
            separators=(",", ":"),
            ensure_ascii=True,
        ),
        flush=True,
    )