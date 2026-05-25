from __future__ import annotations

import logging
from typing import Protocol

from runtime_v2.application.shutdown.errors import (
    StopAlreadyInProgress,
    WorkerAlreadyStopped,
    KUBERNETES_TERMINATION_REASON,
)
from runtime_v2.application.shutdown.ports import (
    LifecycleStopInitiator,
    WorkerStopRunner,
    BackgroundTaskRunner,
)

_LOG = logging.getLogger(__name__)

class CooperativeShutdownCoordinator:
    """
    Single idempotent entry point for cooperative worker shutdown.

    Inbound adapters such as HTTP stop and Kubernetes SIGTERM should both call this
    coordinator so only one background worker shutdown runs.
    """

    def __init__(
        self,
        *,
        lifecycle: LifecycleStopInitiator,
        worker_app: WorkerStopRunner,
        background_runner: BackgroundTaskRunner,
    ) -> None:
        self._lifecycle = lifecycle
        self._worker_app = worker_app
        self._background_runner = background_runner

    def request_http_stop(self, reason: str) -> dict[str, object]:
        """
        Initiate shutdown from HTTP stop request.

        This may raise StopAlreadyInProgress or WorkerAlreadyStopped so the HTTP
        adapter can map those errors to the correct HTTP response.
        """
        result = self._lifecycle.initiate_stop_from_request(reason)
        self._ensure_shutdown_started()
        return result

    def request_sigterm_shutdown(self) -> None:
        """
        Initiate shutdown from Kubernetes SIGTERM.

        This method must never raise to the signal handler.
        """
        try:
            self._lifecycle.initiate_stop_from_request(
                KUBERNETES_TERMINATION_REASON
            )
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
        except Exception:
            _LOG.exception("kubernetes_sigterm_initiate_failed")

        self._ensure_shutdown_started()

    def _ensure_shutdown_started(self) -> None:
        started = self._background_runner.start_once(
            name="swr-cooperative-shutdown",
            target=self._run_shutdown,
        )

        if not started:
            _LOG.info(
                "cooperative_shutdown_thread_ignored reason=%s",
                "shutdown_thread_already_started",
            )

    def _run_shutdown(self) -> None:
        try:
            self._worker_app.stop(
                emit_termination_signal=False,
                suppress_stopping_phase_stdout=True,
            )
        except Exception:
            _LOG.exception("cooperative_shutdown_worker_stop_failed")