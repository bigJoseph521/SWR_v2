from __future__ import annotations

import threading
from collections.abc import Callable
from runtime_v2.application.shutdown.ports import BackgroundTaskRunner

class BackgroundThreadRunner(BackgroundTaskRunner):
    """
    Starts one background thread for a named task.

    Infrastructure owns the threading implementation. Application only depends
    on the BackgroundTaskRunner protocol.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started_names: set[str] = set()

    def start_once(
        self,
        *,
        name: str,
        target: Callable[[], None],
    ) -> bool:
        with self._lock:
            if name in self._started_names:
                return False

            self._started_names.add(name)

        threading.Thread(
            target=target,
            name=name,
            daemon=True,
        ).start()

        return True