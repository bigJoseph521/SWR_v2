from __future__ import annotations

from typing import Protocol

from runtime_v2.application.bootstrap.sdk_contract import (
    SdkContractValidationResult,
)
from runtime_v2.infrastructure.filesystem.entrypoint_loader import (
    EntrypointLoadResult,
)


class SdkContractValidatorPort(Protocol):
    def validate(self, entrypoint: EntrypointLoadResult) -> SdkContractValidationResult:
        ...