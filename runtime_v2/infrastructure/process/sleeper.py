from __future__ import annotations

import time

from runtime_v2.application.worker.ports import Sleeper


class TimeSleeper(Sleeper):
    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)