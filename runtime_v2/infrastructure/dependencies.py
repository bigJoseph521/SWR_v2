from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from runtime.bootstrap.launch_spec import LaunchSpec
from runtime.bootstrap.strategy_instance_manager import (
    StrategyInstanceManager,
)
from runtime.bootstrap.validator import LaunchSpecValidator
from runtime.config.logging import (
    build_runtime_log_context,
    configure_logging,
)
from runtime.config.settings import Settings
from runtime.domain.errors import (
    RuntimeWorkerReasonCode,
    WorkerErrorCode,
)
from runtime.domain.worker_identity import WorkerIdentity
from runtime.observability.logger import (
    RuntimeBoundLogger,
    bind_runtime_context,
)
from runtime.runtime.dependencies import (
    RuntimeDependencies,
    build_runtime_dependencies,
)
from runtime.runtime.heartbeat_periodic import HeartbeatPeriodicJobs
from runtime.runtime.mode_policy import ModePolicy, get_mode_policy
from runtime.transport.risk_grpc_client import build_risk_grpc_client

from runtime_v2.application.bootstrap.bootstrap_pipeline import BootstrapPipeline
from runtime_v2.application.lifecycle.service import LifecycleService
from runtime_v2.application.worker.worker_app import WorkerApp
from runtime_v2.infrastructure.filesystem.artifact_fetcher import ArtifactFetcher
from runtime_v2.infrastructure.filesystem.artifact_verifier import ArtifactVerifier
from runtime_v2.infrastructure.filesystem.entrypoint_loader import EntrypointLoader
from runtime_v2.infrastructure.observability.internal_state_write import (
    StdoutInternalStateWriter,
)
from runtime_v2.infrastructure.process.sleeper import TimeSleeper
from runtime_v2.infrastructure.time.system_clock import SystemClock
from runtime_v2.infrastructure.validation.mypy_runner import MypyRunner
from runtime_v2.infrastructure.validation.sdk_contract_validator import (
    SdkContractValidator,
)


class _NoopManagerClient:
    def emit_signal(self, payload: dict[str, object]) -> dict[str, object]:
        return {"accepted": True, "signal_type": payload.get("signal_type")}


class _NoopRiskClient:
    def submit_order_intent(self, payload: dict[str, object]) -> dict[str, object]:
        return {
            "accepted": False,
            "reason_code": RuntimeWorkerReasonCode.BOUND_DEPENDENCY_UNAVAILABLE.value,
            "error_code": WorkerErrorCode.DEPENDENCY_UNHEALTHY.value,
        }

    def submit_cancel_order_intent(
        self, payload: dict[str, object]
    ) -> dict[str, object]:
        return {
            "accepted": False,
            "reason_code": RuntimeWorkerReasonCode.BOUND_DEPENDENCY_UNAVAILABLE.value,
            "error_code": WorkerErrorCode.DEPENDENCY_UNHEALTHY.value,
        }

    def submit_replace_order_intent(
        self, payload: dict[str, object]
    ) -> dict[str, object]:
        return {
            "accepted": False,
            "reason_code": RuntimeWorkerReasonCode.BOUND_DEPENDENCY_UNAVAILABLE.value,
            "error_code": WorkerErrorCode.DEPENDENCY_UNHEALTHY.value,
        }


@dataclass(frozen=True, slots=True)
class DependencyContainer:
    settings: Settings
    launch_spec: LaunchSpec
    worker_identity: WorkerIdentity
    mode_policy: ModePolicy
    launch_spec_validator: LaunchSpecValidator
    bootstrap_pipeline: BootstrapPipeline
    runtime_dependencies_initializer: Callable[[], RuntimeDependencies]
    lifecycle_service: LifecycleService
    worker_app: WorkerApp


def _build_worker_identity(launch_spec: LaunchSpec) -> WorkerIdentity:
    return WorkerIdentity(
        runtime_id=launch_spec.runtime_id,
        tenant_id=launch_spec.tenant_id,
        strategy_version_id=launch_spec.strategy_version_id,
        mode=launch_spec.mode,
        trader_id=launch_spec.trader_id,
        account_id=launch_spec.account_id,
        artifact_uri=launch_spec.artifact_uri,
        artifact_digest=launch_spec.artifact_digest,
        entrypoint=launch_spec.entrypoint,
        launch_attempt=launch_spec.launch_attempt,
    )


def build_dependency_container(
    settings: Settings,
    *,
    manager_client: object | None = None,
    strategy_instance_manager: StrategyInstanceManager | None = None,
    bootstrap_pipeline: BootstrapPipeline | None = None,
) -> DependencyContainer:
    launch_spec = settings.launch_spec
    mode_policy = get_mode_policy(launch_spec.mode)
    worker_identity = _build_worker_identity(launch_spec)

    launch_spec_validator = LaunchSpecValidator()

    if bootstrap_pipeline is None:
        mypy_runner = MypyRunner(
            project_root=Path(settings.project_root),
            result_path=Path(settings.project_root) / "mypy_result.txt",
        )
        sdk_validator = SdkContractValidator(mypy_runner=mypy_runner)
        bootstrap_pipeline = BootstrapPipeline(
            fetcher=ArtifactFetcher(
                work_root=Path(settings.work_root),
                strategy_bundle_base=settings.bundle_resolve_base_dir,
                artifact_local_base=settings.artifact_local_base_path,
            ),
            verifier=ArtifactVerifier(),
            entrypoint_loader=EntrypointLoader(),
            sdk_validator=sdk_validator,
        )

    base_logger = configure_logging()
    runtime_log_context = build_runtime_log_context(
        settings=settings, worker_identity=worker_identity
    )

    def bind_logger() -> RuntimeBoundLogger:
        return bind_runtime_context(base_logger, runtime_log_context)

    effective_manager_client = manager_client or _NoopManagerClient()
    effective_risk_client: object = _NoopRiskClient()
    if not settings.disable_order_intent_grpc:
        risk_target = (settings.risk_grpc_target or "").strip()
        if risk_target:
            risk_client = build_risk_grpc_client(
                target=risk_target,
                timeout_seconds=settings.risk_grpc_timeout_seconds,
            )
            if risk_client is not None:
                effective_risk_client = risk_client

    runtime_dependencies_cache: RuntimeDependencies | None = None
    lifecycle_service: LifecycleService | None = None
    lifecycle_ref: list[LifecycleService | None] = [None]

    def heartbeat_tick() -> None:
        svc = lifecycle_ref[0]
        if svc is not None:
            svc.emit_periodic_heartbeat()

    heartbeat_periodic = HeartbeatPeriodicJobs(
        on_tick=heartbeat_tick,
        interval_seconds=settings.heartbeat_interval_seconds,
    )

    def initialize_runtime_dependencies() -> RuntimeDependencies:
        nonlocal runtime_dependencies_cache
        if runtime_dependencies_cache is None:
            runtime_dependencies_cache = build_runtime_dependencies(
                launch_spec.mode,
                manager_client=effective_manager_client,
                runtime_identity=worker_identity,
                risk_client=effective_risk_client,
                on_first_data=(
                    lifecycle_service.mark_first_data_received
                    if lifecycle_service is not None
                    else None
                ),
                heartbeat_log_enabled=settings.heartbeat_log_enabled,
            )
        return runtime_dependencies_cache

    closeables_list: list[object] = [
        effective_manager_client,
        effective_risk_client,
    ]

    lifecycle_service = LifecycleService(
        launch_spec=launch_spec,
        launch_payload=settings.launch_payload,
        worker_identity=worker_identity,
        launch_spec_validator=launch_spec_validator,
        bootstrap_pipeline=bootstrap_pipeline,
        log_binder=bind_logger,
        runtime_dependencies_initializer=initialize_runtime_dependencies,
        strategy_instance_manager=strategy_instance_manager
        or StrategyInstanceManager(),
        periodic_jobs=heartbeat_periodic,
        closeables=tuple(closeables_list),
        worker_runtime_settings=settings,
    )
    lifecycle_ref[0] = lifecycle_service
    worker_app = WorkerApp(
        lifecycle=lifecycle_service,
        sleeper=TimeSleeper(),
        clock=SystemClock(),
        state_writer=StdoutInternalStateWriter(),
    )

    return DependencyContainer(
        settings=settings,
        launch_spec=launch_spec,
        worker_identity=worker_identity,
        mode_policy=mode_policy,
        launch_spec_validator=launch_spec_validator,
        bootstrap_pipeline=bootstrap_pipeline,
        runtime_dependencies_initializer=initialize_runtime_dependencies,
        lifecycle_service=lifecycle_service,
        worker_app=worker_app,
    )
