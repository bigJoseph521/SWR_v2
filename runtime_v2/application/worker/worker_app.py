from __future__ import annotations

from typing import Any

from runtime_v2.application.lifecycle.service import LifecycleService
from runtime_v2.application.worker.ports import Clock, InternalStateWriter, Sleeper
from runtime_v2.domain.lifecycle import RuntimePhase


class WorkerApp:
    def __init__(
        self,
        *,
        lifecycle: LifecycleService,
        sleeper: Sleeper,
        clock: Clock,
        state_writer: InternalStateWriter,
    ) -> None:
        self._lifecycle = lifecycle
        self._sleeper = sleeper
        self._clock = clock
        self._state_writer = state_writer

    def start(self) -> None:
        self._lifecycle.start()

    def stop(
        self,
        *,
        emit_termination_signal: bool = True,
        suppress_stopping_phase_stdout: bool = False,
        termination_reason_code: str | None = None,
        termination_message: str | None = None,
    ) -> bool:
        return self._lifecycle.stop(
            emit_termination_signal=emit_termination_signal,
            suppress_stopping_phase_stdout=suppress_stopping_phase_stdout,
            termination_reason_code=termination_reason_code,
            termination_message=termination_message,
        )

    def run(self) -> None:
        startup_failed = False

        try:
            self._lifecycle.run()
        except Exception:
            startup_failed = True

        self._write_waiting_for_first_data_state(startup_failed=startup_failed)

        try:
            if not startup_failed:
                while (
                    self._lifecycle.phase in (RuntimePhase.READY, RuntimePhase.RUNNING)
                    and not self._lifecycle.first_data_received
                ):
                    print("Waiting for data", flush=True)
                    self._sleeper.sleep(60.0)

            while self._lifecycle.phase in (
                RuntimePhase.READY,
                RuntimePhase.RUNNING,
                RuntimePhase.FAILED,
            ):
                self._sleeper.sleep(0.5)

        except KeyboardInterrupt:
            self._handle_keyboard_interrupt()

    def _handle_keyboard_interrupt(self) -> None:
        if self._lifecycle.phase in (
            RuntimePhase.STOPPED,
            RuntimePhase.FAILED,
        ):
            return

        self._lifecycle.stop(
            emit_termination_signal=True,
            termination_reason_code="MANUAL_STOP_REQUESTED",
            termination_message="Interrupted by operator (Ctrl+C).",
        )

    def _write_waiting_for_first_data_state(self, *, startup_failed: bool) -> None:
        runtime_meta = self._lifecycle.runtime_metadata

        waiting_reason = (
            "BOOTSTRAP_FAILED_AWAIT_FIRST_DATA"
            if startup_failed
            else "AWAIT_FIRST_DATA"
        )

        launch_attempt_raw: Any = runtime_meta.get("launch_attempt")

        status_message: dict[str, object] = {
            "event_id": "worker_waiting_for_data",
            "event_name": "worker.state.waiting_for_first_data",
            "event_version": 1,
            "producer": "strategy-worker-runtime",
            "occurred_at": self._clock.now_utc().isoformat().replace("+00:00", "Z"),
            "correlation_id": "",
            "causation_id": "",
            "tenant_id": str(runtime_meta.get("tenant_id") or ""),
            "account_id": str(runtime_meta.get("account_id") or ""),
            "runtime_id": str(runtime_meta.get("runtime_id") or ""),
            "worker_identity": str(runtime_meta.get("worker_identity") or ""),
            "launch_attempt": int(launch_attempt_raw or 0),
            "strategy_version_id": str(runtime_meta.get("strategy_version_id") or ""),
            "payload": {
                "reason_code": waiting_reason,
            },
        }

        self._state_writer.write(status_message)
