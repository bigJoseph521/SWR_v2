from __future__ import annotations

from datetime import datetime, timezone

from runtime_v2.application.worker.ports import Clock


class SystemClock(Clock):
    def now_utc(self) -> datetime:
        return datetime.now(timezone.utc)