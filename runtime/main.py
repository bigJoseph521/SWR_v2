from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Mapping

# Load protobuf well-known types before any generated *_pb2 (descriptor pool).
import google.protobuf.empty_pb2  # noqa: F401
import google.protobuf.struct_pb2  # noqa: F401
import google.protobuf.timestamp_pb2  # noqa: F401

from runtime.application.cooperative_shutdown import (
    CooperativeShutdownCoordinator,
    install_sigterm_handler,
)
from runtime.application.worker_stop_application import WorkerStopApplicationImpl
from runtime.application.dependency_container import build_dependency_container
from runtime.bootstrap.launch_spec import LaunchSpecValidationError
from runtime.bootstrap.minimal_env_validation import validate_minimal_env_from_environ
from runtime.bootstrap.srm_env_status_report import (
    is_runtime_context_fetch_failure,
    print_minimal_env_validation_outcome,
    print_runtime_context_fetch_failure_outcome,
    report_minimal_env_validation_to_srm,
    report_runtime_context_fetch_failure_to_srm,
)
from runtime.bootstrap.strategy_bundle_loader import (
    default_bundle_setting_path,
    read_bundle_json,
)
from runtime.config.settings import Settings, load_settings
from runtime.domain.errors import RuntimeWorkerReasonCode, WorkerErrorCode
from runtime.integration.manager_gateway import _derive_field_buckets_from_field_errors
from runtime.transport.control_plane_envelope_log import (
    BANNER_WR_TO_RM,
    write_control_plane_envelope,
)
from runtime.transport.http.stop_control_server import StopControlHttpServer
from runtime.transport.manager_client import build_manager_client


def _identity_from_raw_bundle(data: Mapping[str, Any]) -> dict[str, object]:
    runtime_id = str(data.get("runtime_id") or "").strip()
    tenant_id = str(data.get("tenant_id") or "").strip()
    account_id = str(data.get("account_id") or "").strip()
    strategy_version_id = str(data.get("strategy_version_id") or "").strip()
    launch_attempt_raw = data.get("launch_attempt", "")
    try:
        launch_attempt = int(launch_attempt_raw)
    except (TypeError, ValueError):
        launch_attempt = 0
    worker_identity = (
        f"{runtime_id}:{strategy_version_id}:{launch_attempt}"
        if runtime_id and strategy_version_id and launch_attempt > 0
        else ""
    )
    return {
        "runtime_id": runtime_id,
        "tenant_id": tenant_id,
        "account_id": account_id,
        "strategy_version_id": strategy_version_id,
        "launch_attempt": launch_attempt,
        "worker_identity": worker_identity,
    }


def _emit_validation_failure_to_manager(
    *,
    manager_client: object,
    exc: Exception,
    identity: dict[str, object],
) -> None:
    emitter = getattr(manager_client, "emit_signal", None)
    if not callable(emitter):
        return
    occurred_at = datetime.now(timezone.utc)
    field_errors: dict[str, object]
    reason = "validation_runtime_error"
    if isinstance(exc, LaunchSpecValidationError):
        reason = exc.reason
        field_errors = dict(exc.field_errors)
    else:
        field_errors = {"payload": str(exc)}
    missed_fields, invalid_fields, empty_fields = (
        _derive_field_buckets_from_field_errors(field_errors)
    )

    envelope = {
        "signal_type": "bootstrap_failed",
        "identity": identity,
        "occurred_at": occurred_at,
        "event_id": "",
        "event_name": "",
        "event_version": 1,
        "producer": "strategy-worker-runtime",
        "correlation_id": "",
        "causation_id": "",
        "payload": {
            "occurred_at": occurred_at,
            "reason_code": RuntimeWorkerReasonCode.BOOTSTRAP_METADATA_INCONSISTENT.value,
            "error_code": WorkerErrorCode.BOOTSTRAP_FAILED.value,
            "missed_fields": missed_fields,
            "invalid_fields": invalid_fields,
            "empty_fields": empty_fields,
            "passed": [],
            "failed": ["validate_launch_metadata"],
            "not_checked": [
                "artifact_fetch",
                "artifact_verify",
                "entrypoint_load",
                "sdk_validate",
            ],
            "details": {
                "reason": reason,
                "field_errors": field_errors,
            },
        },
    }
    id_ = identity
    la = int(id_.get("launch_attempt") or 0)
    if la < 1:
        la = 1
    write_control_plane_envelope(
        banner=BANNER_WR_TO_RM,
        message={
            "event_id": str(envelope.get("event_id") or ""),
            "event_name": str(envelope.get("event_name") or "runtime.launch_failed"),
            "event_version": int(envelope.get("event_version") or 1),
            "producer": str(envelope.get("producer") or "strategy-worker-runtime"),
            "occurred_at": occurred_at.astimezone(timezone.utc)
            .isoformat()
            .replace("+00:00", "Z"),
            "correlation_id": str(envelope.get("correlation_id") or ""),
            "causation_id": str(envelope.get("causation_id") or ""),
            "tenant_id": str(id_.get("tenant_id") or ""),
            "account_id": str(id_.get("account_id") or ""),
            "runtime_id": str(id_.get("runtime_id") or ""),
            "worker_identity": str(id_.get("worker_identity") or ""),
            "launch_attempt": la,
            "strategy_version_id": str(id_.get("strategy_version_id") or ""),
            "payload": dict(envelope["payload"]),
        },
    )
    try:
        emitter(envelope)
    except Exception:
        pass


def _print_startup_validation_error(exc: Exception) -> None:
    if isinstance(exc, LaunchSpecValidationError):
        message = {
            "error": "LAUNCH_SPEC_INVALID",
            "reason": exc.reason,
            "field_errors": dict(exc.field_errors),
        }
        print(json.dumps(message, separators=(",", ":"), ensure_ascii=True), flush=True)
        return
    print(f"startup_validation_failed: {exc}", flush=True)


def main() -> None:
    minimal_env = validate_minimal_env_from_environ()
    srm_env_report = report_minimal_env_validation_to_srm(minimal_env)
    print_minimal_env_validation_outcome(minimal_env, srm_response=srm_env_report)
    if not minimal_env.valid:
        raise SystemExit(2)

    raw: dict[str, Any] = {}
    bundle_path = default_bundle_setting_path()
    if bundle_path.is_file():
        try:
            raw = read_bundle_json(bundle_path)
        except Exception:
            raw = {}

    manager_client = build_manager_client()
    try:
        settings = load_settings()
    except Exception as exc:
        if (
            is_runtime_context_fetch_failure(exc)
            and minimal_env.valid
            and minimal_env.snapshot is not None
        ):
            context_report = report_runtime_context_fetch_failure_to_srm(
                exc,
                snapshot=minimal_env.snapshot,
            )
            print_runtime_context_fetch_failure_outcome(
                exc,
                srm_response=context_report,
            )
        _emit_validation_failure_to_manager(
            manager_client=manager_client,
            exc=exc,
            identity=_identity_from_raw_bundle(raw),
        )
        _print_startup_validation_error(exc)
        raise SystemExit(2) from None

    manager_client = build_manager_client(
        srm_base_url=settings.strategy_runtime_manager_base_url,
        owner_resource_id=settings.deployment_id,
        heartbeat_timeout_seconds=settings.runtime_manager_heartbeat_timeout_seconds,
    )

    container = build_dependency_container(
        settings,
        manager_client=manager_client,
    )
    stop_application = WorkerStopApplicationImpl(
        launch_spec=container.launch_spec,
        lifecycle_service=container.lifecycle_service,
        worker_app=container.worker_app,
    )
    shutdown_coordinator = CooperativeShutdownCoordinator(
        runtime_id=container.launch_spec.runtime_id,
        stop_application=stop_application,
    )
    if install_sigterm_handler(shutdown_coordinator):
        print(
            f"kubernetes SIGTERM handler installed (pid={os.getpid()})",
            flush=True,
        )

    def _on_http_stop_requested(reason: str) -> dict[str, object]:
        return shutdown_coordinator.request_http_stop(reason)

    stop_http_server: StopControlHttpServer | None = None
    http_bind = (settings.worker_control_http_bind or "").strip()
    if http_bind:
        stop_http_server = StopControlHttpServer(
            bind_address=http_bind,
            on_stop_requested=_on_http_stop_requested,
        )
        stop_http_server.start()
        print(
            f"worker control HTTP POST /internal/v1/stop on {stop_http_server.listen_address} "
            f"(pid={os.getpid()})",
            flush=True,
        )

    try:
        container.worker_app.run()
    finally:
        if stop_http_server is not None:
            stop_http_server.stop()


if __name__ == "__main__":
    main()
