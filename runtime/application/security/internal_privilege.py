from __future__ import annotations
from enum import StrEnum
# ============================================================================
# Internal privilege / trusted caller classes
# ============================================================================

class InternalPrivilege(StrEnum):
    """
    Canonical internal privilege classes used across worker/runtime contracts.
    """

    RUNTIME_SUBSTRATE = "internal:runtimes:substrate"
    RUNTIME_CONTROL = "internal:runtimes:control"
