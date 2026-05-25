from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

from runtime_v2.application.bootstrap.failures import BootstrapFailure
from runtime_v2.application.bootstrap.sdk_contract import (
    SdkContractValidationResult,
    SdkContractValidatorPort,
)
from runtime_v2.application.launch.launch_spec import LaunchSpec
from runtime_v2.infrastructure.filesystem.artifact_fetcher import ArtifactFetchResult
from runtime_v2.infrastructure.filesystem.artifact_verifier import (
    ArtifactVerificationResult,
)
from runtime_v2.infrastructure.filesystem.entrypoint_loader import (
    EntrypointLoadResult,
)


class ArtifactFetcherPort(Protocol):
    def fetch(self, launch_spec: LaunchSpec) -> ArtifactFetchResult:
        ...


class ArtifactVerifierPort(Protocol):
    def verify(self, fetch_result: ArtifactFetchResult) -> ArtifactVerificationResult:
        ...


class EntrypointLoaderPort(Protocol):
    def load(
        self,
        *,
        launch_spec: LaunchSpec,
        fetch_result: ArtifactFetchResult,
    ) -> EntrypointLoadResult:
        ...


@dataclass(frozen=True, slots=True)
class BootstrapPipelineSuccess:
    artifact: ArtifactFetchResult
    verification: ArtifactVerificationResult
    entrypoint: EntrypointLoadResult
    sdk_validation: SdkContractValidationResult


@dataclass(frozen=True, slots=True)
class BootstrapPipelineResult:
    success: bool
    success_payload: BootstrapPipelineSuccess | None = None
    failure: BootstrapFailure | None = None


class BootstrapPersistencePort(Protocol):
    def on_bootstrap_start(
        self,
        launch_spec: LaunchSpec,
        *,
        observed_at: datetime,
    ) -> None:
        ...

    def on_bootstrap_failure(
        self,
        launch_spec: LaunchSpec,
        failure: BootstrapFailure,
        *,
        occurred_at: datetime,
        observed_at: datetime,
    ) -> None:
        ...

    def on_bootstrap_success(
        self,
        launch_spec: LaunchSpec,
        success: BootstrapPipelineSuccess,
        *,
        occurred_at: datetime,
        observed_at: datetime,
    ) -> None:
        ...


class BootstrapPipeline:
    def __init__(
        self,
        *,
        fetcher: ArtifactFetcherPort,
        verifier: ArtifactVerifierPort,
        entrypoint_loader: EntrypointLoaderPort,
        sdk_validator: SdkContractValidatorPort,
        persistence: BootstrapPersistencePort | None = None,
    ) -> None:
        self._fetcher = fetcher
        self._verifier = verifier
        self._entrypoint_loader = entrypoint_loader
        self._sdk_validator = sdk_validator
        self._persistence = persistence

    def _utc_now(self) -> datetime:
        return datetime.now(timezone.utc)

    def run(self, launch_spec: LaunchSpec) -> BootstrapPipelineResult:
        started_at = self._utc_now()

        if self._persistence is not None:
            self._persistence.on_bootstrap_start(
                launch_spec,
                observed_at=started_at,
            )

        try:
            artifact = self._fetcher.fetch(launch_spec)
            verification = self._verifier.verify(artifact)
            entrypoint = self._entrypoint_loader.load(
                launch_spec=launch_spec,
                fetch_result=artifact,
            )
            sdk_validation = self._sdk_validator.validate(entrypoint)

        except BootstrapFailure as exc:
            observed_at = self._utc_now()

            if self._persistence is not None:
                self._persistence.on_bootstrap_failure(
                    launch_spec=launch_spec,
                    failure=exc,
                    occurred_at=observed_at,
                    observed_at=observed_at,
                )

            return BootstrapPipelineResult(
                success=False,
                failure=exc,
            )

        result = BootstrapPipelineResult(
            success=True,
            success_payload=BootstrapPipelineSuccess(
                artifact=artifact,
                verification=verification,
                entrypoint=entrypoint,
                sdk_validation=sdk_validation,
            ),
        )

        observed_at = self._utc_now()

        if self._persistence is not None:
            assert result.success_payload is not None
            self._persistence.on_bootstrap_success(
                launch_spec=launch_spec,
                success=result.success_payload,
                occurred_at=observed_at,
                observed_at=observed_at,
            )

        return result