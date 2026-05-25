from __future__ import annotations

from datetime import date, datetime
from typing import Protocol

from runtime_v2.domain.errors import WorkerModeNotSupportedError
from runtime_v2.application.policy.mode_policy import (
    Capability,
    ModePolicy,
    require_capability,
)


def default_today(now_ts: datetime) -> date:
    """Calendar date in the timezone of ``now_ts``."""
    return now_ts.date()


class Clock(Protocol):
    def now(self) -> datetime:
        ...


def validate_wall_clock_supported(policy: ModePolicy) -> None:
    require_capability(policy, Capability.WALL_CLOCK)

    if policy.mode.value not in ("PAPER", "LIVE"):
        raise WorkerModeNotSupportedError(mode=policy.mode.value)