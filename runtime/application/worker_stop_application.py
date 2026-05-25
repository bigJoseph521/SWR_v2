from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from runtime.application.lifecycle_service import LifecycleService
from runtime.application.stop_worker_command import StopWorkerCommand
from runtime.application.worker_app import WorkerApp
from runtime.bootstrap.launch_spec import LaunchSpec
from runtime.domain.errors import RuntimeWorkerReasonCode


class WorkerStopTargetMismatchError(ValueError):
    """Stop command ``runtime_id`` does not match this worker process."""


@dataclass(slots=True)
class WorkerStopApplicationImpl:
    """
    Handles :class:`StopWorkerCommand` for cooperative shutdown (HTTP and SIGTERM).

    Reports STOPPING to SRM via :meth:`LifecycleService.initiate_stop_from_request`;
    the caller must run :meth:`WorkerApp.stop` on a background thread afterward.
    """

    launch_spec: LaunchSpec
    lifecycle_service: LifecycleService
    worker_app: WorkerApp

    def stop_worker(self, command: StopWorkerCommand) -> dict[str, Any]:
        if command.runtime_id != self.launch_spec.runtime_id:
            raise WorkerStopTargetMismatchError(
                "StopWorker rejected: runtime_id does not match this process.",
            )
        self.lifecycle_service.record_manager_stop_request_checkpoint()
        return self.lifecycle_service.initiate_stop_from_request(command.reason)

    def run_worker_shutdown_after_stop_accepted(
        self,
        command: StopWorkerCommand,
        *,
        emit_termination_signal: bool = False,
        suppress_stopping_phase_stdout: bool = True,
    ) -> bool:
        """Complete shutdown after :meth:`stop_worker` accepted the command."""
        termination_reason_code = _termination_reason_code_for_command(command)
        return self.worker_app.stop(
            emit_termination_signal=emit_termination_signal,
            suppress_stopping_phase_stdout=suppress_stopping_phase_stdout,
            termination_reason_code=termination_reason_code,
        )


def _termination_reason_code_for_command(command: StopWorkerCommand) -> str:
    from runtime.bootstrap.srm_env_status_report import KUBERNETES_TERMINATION_REASON

    if command.reason.strip() == KUBERNETES_TERMINATION_REASON:
        return KUBERNETES_TERMINATION_REASON
    return RuntimeWorkerReasonCode.STOP_REQUESTED.value
