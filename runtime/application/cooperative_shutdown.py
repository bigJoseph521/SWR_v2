"""Cooperative worker shutdown from HTTP stop and Kubernetes SIGTERM."""

from __future__ import annotations

import logging
import signal
import threading
from typing import Protocol

from runtime.application.stop_worker_command import StopWorkerCommand
from runtime.application.worker_stop_application import WorkerStopTargetMismatchError
from runtime.bootstrap.srm_env_status_report import KUBERNETES_TERMINATION_REASON
from runtime.transport.http.stop_control_server import (
    StopAlreadyInProgress,
    WorkerAlreadyStopped,
)

_LOG = logging.getLogger(__name__)


class _WorkerStopApplication(Protocol):
    def stop_worker(self, command: StopWorkerCommand) -> dict[str, object]: ...

    def run_worker_shutdown_after_stop_accepted(
        self,
        command: StopWorkerCommand,
        *,
        emit_termination_signal: bool = False,
        suppress_stopping_phase_stdout: bool = True,
    ) -> bool: ...


class CooperativeShutdownCoordinator:
    """
    Single idempotent entry for cooperative shutdown.

    HTTP ``POST /internal/v1/stop`` and Kubernetes SIGTERM build a
    :class:`StopWorkerCommand` and delegate to :class:`WorkerStopApplicationImpl`.
    """

    def __init__(
        self,
        *,
        runtime_id: str,
        stop_application: _WorkerStopApplication,
    ) -> None:
        self._runtime_id = runtime_id.strip()
        self._stop_application = stop_application
        self._thread_lock = threading.Lock()
        self._shutdown_thread_started = False
        self._last_accepted_command: StopWorkerCommand | None = None

    def request_http_stop(self, reason: str) -> dict[str, object]:
        """Initiate shutdown for manager HTTP stop; propagates stop conflicts to HTTP 409."""
        command = StopWorkerCommand(
            runtime_id=self._runtime_id,
            reason=(reason or "").strip() or "STOP_REQUESTED",
        )
        body = self._stop_application.stop_worker(command)
        self._last_accepted_command = command
        self._ensure_shutdown_thread()
        return body

    def request_sigterm_shutdown(self) -> None:
        """Initiate shutdown for Kubernetes SIGTERM; never raises to the signal handler."""
        command = StopWorkerCommand(
            runtime_id=self._runtime_id,
            reason=KUBERNETES_TERMINATION_REASON,
        )
        try:
            self._stop_application.stop_worker(command)
        except StopAlreadyInProgress:
            _LOG.info(
                "kubernetes_sigterm_ignored reason=%s",
                "shutdown_already_in_progress",
            )
        except WorkerAlreadyStopped:
            _LOG.info(
                "kubernetes_sigterm_ignored reason=%s",
                "worker_already_stopped",
            )
            return
        except WorkerStopTargetMismatchError:
            _LOG.error("kubernetes_sigterm_rejected runtime_id_mismatch")
            return
        except Exception:
            _LOG.exception("kubernetes_sigterm_initiate_failed")
            return
        self._last_accepted_command = command
        self._ensure_shutdown_thread()

    def _ensure_shutdown_thread(self) -> None:
        with self._thread_lock:
            if self._shutdown_thread_started:
                return
            self._shutdown_thread_started = True
        command = self._last_accepted_command
        threading.Thread(
            target=self._run_shutdown,
            args=(command,),
            name="swr-cooperative-shutdown",
            daemon=True,
        ).start()

    def _run_shutdown(self, command: StopWorkerCommand | None) -> None:
        if command is None:
            _LOG.error("cooperative_shutdown_missing_stop_command")
            return
        try:
            self._stop_application.run_worker_shutdown_after_stop_accepted(
                command,
                emit_termination_signal=False,
                suppress_stopping_phase_stdout=True,
            )
        except Exception:
            _LOG.exception("cooperative_shutdown_worker_stop_failed")


def install_sigterm_handler(coordinator: CooperativeShutdownCoordinator) -> bool:
    """
    Install a process SIGTERM handler when the platform supports it.

    Returns True when a handler was registered.
    """
    if not hasattr(signal, "SIGTERM"):
        return False

    handler_lock = threading.Lock()
    handler_invoked = False

    def _on_sigterm(signum: int, frame: object | None) -> None:
        del signum, frame
        nonlocal handler_invoked
        with handler_lock:
            if handler_invoked:
                return
            handler_invoked = True
        _LOG.info("kubernetes_sigterm_received")
        try:
            coordinator.request_sigterm_shutdown()
        except Exception:
            _LOG.exception("kubernetes_sigterm_handler_failed")

    signal.signal(signal.SIGTERM, _on_sigterm)
    return True
