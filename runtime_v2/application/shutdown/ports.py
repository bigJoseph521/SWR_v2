from __future__ import annotations
from typing import Protocol

class LifecycleStopInitiator(Protocol):
    def initiate_stop_from_request(self, reason: str) -> dict[str, object]: ...


class WorkerStopRunner(Protocol):
    def stop(
        self,
        *,
        emit_termination_signal: bool = True,
        suppress_stopping_phase_stdout: bool = False,
        termination_reason_code: str | None = None,
        termination_message: str | None = None,
    ) -> bool: ...

class BackgroundTaskRunner(Protocol):
    def start_once(
        self,
        *,
        name: str,
        target: callable,
    ) -> bool:
        ...