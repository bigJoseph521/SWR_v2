from __future__ import annotations

import os


SKIP_ARTIFACT_DIGEST_VALIDATION_ENV = "SWR_SKIP_ARTIFACT_DIGEST_VALIDATION"


def skip_artifact_digest_validation() -> bool:
    """
    Whether strict artifact digest validation should be skipped.

    Temporary escape hatch until manager/registry/SDS always supply artifact_digest.
    """
    # TEMPORARY: default skip enabled until artifact_digest is reliably provided.
    default_skip = True

    raw = os.environ.get(SKIP_ARTIFACT_DIGEST_VALIDATION_ENV)
    if raw is None:
        return default_skip

    return raw.strip().lower() in {"1", "true", "yes", "on"}