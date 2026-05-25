from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from runtime_v2.application.bootstrap.failures import BootstrapFailure
from runtime_v2.application.contracts.srm_status_contract import (
    HEALTH_STATUS_HEALTHY,
    HEALTH_STATUS_UNKNOWN,
    HEALTH_STATUS_UNHEALTHY,
    RUNTIME_STATUS_FAILED,
    RUNTIME_STATUS_RUNNING,
    RUNTIME_STATUS_STARTING,
    RUNTIME_STATUS_STARTUP_FAILED,
    RUNTIME_STATUS_STOPPED,
    RUNTIME_STATUS_STOPPING,
    SRM_STATUS_SOURCE_UPDATE,
    SWR_ENV_VALIDATION_FAILED,
)
from runtime_v2.application.launch.launch_spec import LaunchSpecValidationError
from runtime_v2.application.status.srm_status_mapping import (
    bootstrap_failure_srm_reason_code,
    build_bootstrap_failure_message,
    build_runtime_context_fetch_failure_message,
    build_srm_status_body,
    build_stopping_status_update_body,
    is_failure_shutdown,
    resolve_shutdown_report,
    runtime_context_failure_status,
    shutdown_health_status,
    stopping_status_retryable,
)
from runtime_v2.infrastructure.config.minimal_env_validator import (
    MinimalEnvSnapshot,
    MinimalEnvValidationResult,
)
from runtime_v2.infrastructure.http.SRM_client import post_srm_runtime_status

def post_srm_runtime_status(
    *,
    base_url: str,
    runtime_id: str,
    body: dict[str, Any],
    timeout_seconds: float,
) -> dict[str, object] | None:
    """
    POST runtime status to Strategy Runtime Manager.

    Endpoint:
        POST {base_url}/internal/v1/runtimes/{runtime_id}/status
    """
    safe_base = base_url.rstrip("/")
    url = f"{safe_base}/internal/v1/runtimes/{runtime_id}/status"

    payload = json.dumps(body, separators=(",", ":"), ensure_ascii=True).encode("utf-8")

    req = Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(req, timeout=timeout_seconds) as resp:
            raw = resp.read()
            status = int(resp.getcode() or 200)

    except HTTPError as exc:
        raw = exc.read()
        return {
            "accepted": False,
            "http_status": exc.code,
            "body": raw.decode("utf-8", errors="replace")[:2000],
        }

    except URLError as exc:
        return {
            "accepted": False,
            "error": repr(exc),
        }

    except OSError as exc:
        return {
            "accepted": False,
            "error": repr(exc),
        }

    if not raw:
        return {
            "accepted": 200 <= status < 300,
            "http_status": status,
        }

    text = raw.decode("utf-8", errors="replace")

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return {
            "accepted": 200 <= status < 300,
            "http_status": status,
            "body": text[:2000],
        }

    if isinstance(parsed, dict):
        return {
            "accepted": 200 <= status < 300,
            "http_status": status,
            "body": parsed,
        }

    return {
        "accepted": 200 <= status < 300,
        "http_status": status,
        "body": text[:2000],
    }



def _report_startup_failed_to_srm(
    snapshot: MinimalEnvSnapshot,
    *,
    reason_code: str,
    message: str,
    retryable: bool,
    timeout_seconds: float,
) -> dict[str, object] | None:
    return _report_startup_failed_fields_to_srm(
        runtime_id=snapshot.runtime_id,
        srm_base_url=snapshot.srm_base_url,
        mode=snapshot.mode,
        owner_resource_id=snapshot.deployment_id,
        reason_code=reason_code,
        message=message,
        retryable=retryable,
        timeout_seconds=timeout_seconds,
    )


def _report_startup_failed_fields_to_srm(
    *,
    runtime_id: str,
    srm_base_url: str,
    mode: str,
    owner_resource_id: str,
    reason_code: str,
    message: str,
    retryable: bool,
    timeout_seconds: float,
) -> dict[str, object] | None:
    if not runtime_id.strip() or not srm_base_url.strip():
        return None

    return post_srm_runtime_status(
        base_url=srm_base_url,
        runtime_id=runtime_id,
        body=build_srm_status_body(
            runtime_id=runtime_id,
            mode=mode,
            owner_resource_id=owner_resource_id,
            local_state=RUNTIME_STATUS_STARTUP_FAILED,
            runtime_status=RUNTIME_STATUS_STARTUP_FAILED,
            health_status=HEALTH_STATUS_UNHEALTHY,
            observed_at=datetime.now(timezone.utc),
            source=SRM_STATUS_SOURCE_UPDATE,
            reason_code=reason_code,
            message=message,
            retryable=retryable,
        ),
        timeout_seconds=timeout_seconds,
    )


def report_bootstrap_failure_to_srm(
    failure: BootstrapFailure,
    *,
    runtime_id: str,
    mode: str,
    owner_resource_id: str,
    srm_base_url: str,
    timeout_seconds: float = 30.0,
) -> dict[str, object] | None:
    """
    Report artifact/entrypoint/SDK bootstrap failure via SRM HTTP status update.
    """
    return _report_startup_failed_fields_to_srm(
        runtime_id=runtime_id,
        srm_base_url=srm_base_url,
        mode=mode,
        owner_resource_id=owner_resource_id,
        reason_code=bootstrap_failure_srm_reason_code(failure),
        message=build_bootstrap_failure_message(failure),
        retryable=False,
        timeout_seconds=timeout_seconds,
    )


def report_bootstrap_success_to_srm(
    *,
    runtime_id: str,
    mode: str,
    owner_resource_id: str,
    srm_base_url: str,
    timeout_seconds: float = 30.0,
) -> dict[str, object] | None:
    """
    Report successful bootstrap via SRM HTTP status update.
    """
    if not runtime_id.strip() or not srm_base_url.strip():
        return None

    return post_srm_runtime_status(
        base_url=srm_base_url,
        runtime_id=runtime_id,
        body=build_srm_status_body(
            runtime_id=runtime_id,
            mode=mode,
            owner_resource_id=owner_resource_id,
            local_state=RUNTIME_STATUS_RUNNING,
            runtime_status=RUNTIME_STATUS_RUNNING,
            health_status=HEALTH_STATUS_HEALTHY,
            observed_at=datetime.now(timezone.utc),
            source=SRM_STATUS_SOURCE_UPDATE,
            metadata_empty=True,
        ),
        timeout_seconds=timeout_seconds,
    )


def report_stopping_to_srm(
    *,
    runtime_id: str,
    mode: str,
    owner_resource_id: str,
    srm_base_url: str,
    canonical_reason: str,
    message: str | None,
    retryable: bool | None = None,
    timeout_seconds: float = 30.0,
) -> dict[str, object] | None:
    """
    Report worker entering STOPPING.
    """
    reason_code, resolved_message = resolve_shutdown_report(
        canonical_reason=canonical_reason,
        message=message,
    )

    body = build_srm_status_body(
        runtime_id=runtime_id,
        mode=mode,
        owner_resource_id=owner_resource_id,
        local_state=RUNTIME_STATUS_STOPPING,
        runtime_status=RUNTIME_STATUS_STOPPING,
        health_status=HEALTH_STATUS_UNKNOWN,
        observed_at=datetime.now(timezone.utc),
        source=SRM_STATUS_SOURCE_UPDATE,
        reason_code=reason_code,
        message=resolved_message,
        retryable=retryable,
    )

    return _post_shutdown_status_to_srm(
        runtime_id=runtime_id,
        srm_base_url=srm_base_url,
        body=body,
        timeout_seconds=timeout_seconds,
    )


def report_stopped_to_srm(
    *,
    runtime_id: str,
    mode: str,
    owner_resource_id: str,
    srm_base_url: str,
    canonical_reason: str,
    message: str | None,
    timeout_seconds: float = 30.0,
) -> dict[str, object] | None:
    """
    Report worker STOPPED.
    """
    reason_code, resolved_message = resolve_shutdown_report(
        canonical_reason=canonical_reason,
        message=message,
    )

    body = build_srm_status_body(
        runtime_id=runtime_id,
        mode=mode,
        owner_resource_id=owner_resource_id,
        local_state=RUNTIME_STATUS_STOPPED,
        runtime_status=RUNTIME_STATUS_STOPPED,
        health_status=shutdown_health_status(reason_code),
        observed_at=datetime.now(timezone.utc),
        source=SRM_STATUS_SOURCE_UPDATE,
        reason_code=reason_code,
        message=resolved_message,
    )

    return _post_shutdown_status_to_srm(
        runtime_id=runtime_id,
        srm_base_url=srm_base_url,
        body=body,
        timeout_seconds=timeout_seconds,
    )


def report_failed_shutdown_to_srm(
    *,
    runtime_id: str,
    mode: str,
    owner_resource_id: str,
    srm_base_url: str,
    canonical_reason: str,
    message: str | None,
    timeout_seconds: float = 30.0,
) -> dict[str, object] | None:
    """
    Report worker FAILED after error-detected shutdown.
    """
    reason_code, resolved_message = resolve_shutdown_report(
        canonical_reason=canonical_reason,
        message=message,
    )

    body = build_srm_status_body(
        runtime_id=runtime_id,
        mode=mode,
        owner_resource_id=owner_resource_id,
        local_state=RUNTIME_STATUS_FAILED,
        runtime_status=RUNTIME_STATUS_FAILED,
        health_status=HEALTH_STATUS_UNHEALTHY,
        observed_at=datetime.now(timezone.utc),
        source=SRM_STATUS_SOURCE_UPDATE,
        reason_code=reason_code,
        message=resolved_message,
    )

    return _post_shutdown_status_to_srm(
        runtime_id=runtime_id,
        srm_base_url=srm_base_url,
        body=body,
        timeout_seconds=timeout_seconds,
    )


def report_final_shutdown_to_srm(
    *,
    runtime_id: str,
    mode: str,
    owner_resource_id: str,
    srm_base_url: str,
    canonical_reason: str,
    message: str | None,
    timeout_seconds: float = 30.0,
) -> dict[str, object] | None:
    """
    After successful stop: STOPPED + healthy, or FAILED + unhealthy for error shutdown.
    """
    if is_failure_shutdown(canonical_reason):
        return report_failed_shutdown_to_srm(
            runtime_id=runtime_id,
            mode=mode,
            owner_resource_id=owner_resource_id,
            srm_base_url=srm_base_url,
            canonical_reason=canonical_reason,
            message=message,
            timeout_seconds=timeout_seconds,
        )

    return report_stopped_to_srm(
        runtime_id=runtime_id,
        mode=mode,
        owner_resource_id=owner_resource_id,
        srm_base_url=srm_base_url,
        canonical_reason=canonical_reason,
        message=message,
        timeout_seconds=timeout_seconds,
    )


def initiate_stop_status_update(
    *,
    runtime_id: str,
    mode: str,
    owner_resource_id: str,
    srm_base_url: str,
    reason: str,
    timeout_seconds: float = 30.0,
) -> tuple[dict[str, Any], dict[str, object] | None, str, str]:
    """
    Accept stop request: POST STOPPING to SRM and return the same status body for HTTP.

    Returns:
        (response_body, srm_post_result, canonical_reason, resolved_message)
    """
    from runtime_v2.application.status.srm_status_mapping import (
        canonical_reason_from_stop_request,
        default_shutdown_message,
    )
    from runtime_v2.application.contracts.srm_status_contract import (
        KUBERNETES_TERMINATION_REASON,
    )

    canonical = canonical_reason_from_stop_request(reason)

    stopping_message = (
        default_shutdown_message(canonical)
        if canonical == KUBERNETES_TERMINATION_REASON
        else None
    )

    body = build_stopping_status_update_body(
        runtime_id=runtime_id,
        mode=mode,
        owner_resource_id=owner_resource_id,
        canonical_reason=canonical,
        message=stopping_message,
    )

    reason_code, resolved_message = resolve_shutdown_report(
        canonical_reason=canonical,
        message=stopping_message,
    )

    srm_response = report_stopping_to_srm(
        runtime_id=runtime_id,
        mode=mode,
        owner_resource_id=owner_resource_id,
        srm_base_url=srm_base_url,
        canonical_reason=canonical,
        message=stopping_message,
        retryable=stopping_status_retryable(canonical),
        timeout_seconds=timeout_seconds,
    )

    return body, srm_response, canonical, resolved_message


def report_minimal_env_validation_to_srm(
    result: MinimalEnvValidationResult,
    *,
    timeout_seconds: float = 30.0,
) -> dict[str, object] | None:
    """
    Best-effort status report before full bootstrap.
    """
    snapshot = result.snapshot
    if snapshot is None:
        return None

    if result.valid:
        return post_srm_runtime_status(
            base_url=snapshot.srm_base_url,
            runtime_id=snapshot.runtime_id,
            body=build_srm_status_body(
                runtime_id=snapshot.runtime_id,
                mode=snapshot.mode,
                owner_resource_id=snapshot.deployment_id,
                local_state=RUNTIME_STATUS_STARTING,
                runtime_status=RUNTIME_STATUS_STARTING,
                health_status=HEALTH_STATUS_UNKNOWN,
                observed_at=datetime.now(timezone.utc),
                source=SRM_STATUS_SOURCE_UPDATE,
                metadata_empty=True,
            ),
            timeout_seconds=timeout_seconds,
        )

    return _report_startup_failed_to_srm(
        snapshot,
        reason_code=SWR_ENV_VALIDATION_FAILED,
        message=result.message,
        retryable=False,
        timeout_seconds=timeout_seconds,
    )


def report_runtime_context_fetch_failure_to_srm(
    exc: LaunchSpecValidationError,
    *,
    snapshot: MinimalEnvSnapshot,
    timeout_seconds: float = 30.0,
) -> dict[str, object] | None:
    """
    Report SDS runtime-context fetch/validation failure before process exit.
    """
    reason_code, retryable = runtime_context_failure_status(exc)

    return _report_startup_failed_to_srm(
        snapshot,
        reason_code=reason_code,
        message=build_runtime_context_fetch_failure_message(exc),
        retryable=retryable,
        timeout_seconds=timeout_seconds,
    )


def _post_shutdown_status_to_srm(
    *,
    runtime_id: str,
    srm_base_url: str,
    body: dict[str, Any],
    timeout_seconds: float,
) -> dict[str, object] | None:
    if not runtime_id.strip() or not srm_base_url.strip():
        return None

    metadata = body.get("metadata")
    if not isinstance(metadata, dict):
        return None

    reason_code = str(metadata.get("reason_code") or "").strip()
    message = str(metadata.get("message") or "").strip()

    if not reason_code or not message:
        return None

    return post_srm_runtime_status(
        base_url=srm_base_url,
        runtime_id=runtime_id,
        body=body,
        timeout_seconds=timeout_seconds,
    )