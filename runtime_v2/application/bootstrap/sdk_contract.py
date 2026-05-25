from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol


@dataclass(frozen=True, slots=True)
class SdkContractValidationResult:
    is_valid: bool
    sdk_version_marker: str | None
    validated_type: str
    details: Mapping[str, Any] = field(default_factory=dict)


class SdkContractValidatorPort(Protocol):
    def validate(self, entrypoint: Any) -> SdkContractValidationResult:
        ...