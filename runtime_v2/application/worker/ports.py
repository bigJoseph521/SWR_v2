from __future__ import annotations

from typing import Protocol
from datetime import datetime

class Sleeper(Protocol):
    def sleep(self, seconds: float) -> None:
        ...

class Clock(Protocol):
    def now_utc(self) -> datetime:
        ...


class InternalStateWriter(Protocol):
    def write(self, payload: dict[str, object]) -> None:
        ...