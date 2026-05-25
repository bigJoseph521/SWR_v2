from __future__ import annotations

import importlib
import inspect
from pathlib import Path
from typing import Any, Mapping

from alphovex_sdk.strategy import Strategy as AlphovexStrategy

from runtime_v2.application.bootstrap.failures import SDKContractFailure
from runtime_v2.application.bootstrap.sdk_contract import (
    SdkContractValidationResult,
    SdkContractValidatorPort,
)
from runtime_v2.infrastructure.filesystem.entrypoint_loader import (
    EntrypointLoadResult,
)
from runtime_v2.infrastructure.validation.mypy_runner import MypyRunner


class SdkContractValidator(SdkContractValidatorPort):
    """
    Concrete SDK contract validator.

    Infrastructure owns this implementation because it uses Python runtime details:
    inspect, importlib, alphovex_sdk concrete type checks, and mypy subprocess execution.

    Default contract:
    - Entrypoint must resolve to a class.
    - The class must subclass alphovex_sdk.strategy.Strategy.
    - The class must be instantiable with no required constructor arguments.
    - Optional __strategy_sdk_version__ is enforced when present.
    """

    def __init__(
        self,
        *,
        mypy_runner: MypyRunner | None = None,
        required_methods: tuple[str, ...] = (),
        required_sdk_major: int = 1,
        required_base_type: type[Any] | None = AlphovexStrategy,
    ) -> None:
        self._mypy_runner = mypy_runner
        self._required_methods = required_methods
        self._required_sdk_major = required_sdk_major
        self._required_base_type = required_base_type

    def validate(self, entrypoint: EntrypointLoadResult) -> SdkContractValidationResult:
        candidate = entrypoint.symbol
        instance: Any
        validated_type: str

        if inspect.isclass(candidate):
            if self._required_base_type is not None and not issubclass(
                candidate,
                self._required_base_type,
            ):
                self._sdk_failure(
                    reason_code="sdk_protocol_mismatch",
                    message=(
                        "Resolved strategy class does not implement required "
                        "protocol/base type."
                    ),
                    details={
                        "entrypoint": entrypoint.entrypoint_spec,
                        "required_base_type": self._required_base_type.__name__,
                        "resolved_type": candidate.__name__,
                    },
                )

            try:
                instance = candidate()
            except Exception as exc:
                self._sdk_failure(
                    reason_code="sdk_non_instantiable",
                    message="Resolved strategy class is not instantiable.",
                    details={
                        "entrypoint": entrypoint.entrypoint_spec,
                        "class_name": candidate.__name__,
                        "exception_type": type(exc).__name__,
                        "exception_message": str(exc),
                    },
                )

            validated_type = candidate.__name__

        else:
            if self._required_base_type is not None:
                self._sdk_failure(
                    reason_code="sdk_protocol_mismatch",
                    message=(
                        "Strategy entrypoint must resolve to a strategy class "
                        f"(subclass of {self._required_base_type.__name__}), "
                        "not a bare callable."
                    ),
                    details={
                        "entrypoint": entrypoint.entrypoint_spec,
                        "required_base_type": self._required_base_type.__name__,
                        "resolved_kind": type(candidate).__name__,
                    },
                )

            instance = candidate
            validated_type = type(candidate).__name__

        self._validate_required_methods(instance=instance, entrypoint=entrypoint)

        mypy_validation = self._collect_mypy_validation(entrypoint=entrypoint)

        self._validate_mypy_compatibility(
            entrypoint=entrypoint,
            mypy_validation=mypy_validation,
        )

        marker = self._resolve_sdk_marker(candidate=candidate, instance=instance)

        self._validate_sdk_marker(
            marker=marker,
            entrypoint=entrypoint,
            extra_details=mypy_validation,
        )

        return SdkContractValidationResult(
            is_valid=True,
            sdk_version_marker=marker,
            validated_type=validated_type,
            details={
                "required_methods": self._required_methods,
                "required_base_type": (
                    None
                    if self._required_base_type is None
                    else self._required_base_type.__name__
                ),
                "mypy_validation": mypy_validation,
            },
        )

    def _collect_mypy_validation(
        self,
        *,
        entrypoint: EntrypointLoadResult,
    ) -> dict[str, Any] | None:
        if self._mypy_runner is None:
            return None

        module_file_raw = entrypoint.details.get("module_file")
        if not isinstance(module_file_raw, str) or not module_file_raw.strip():
            return None

        module_file = Path(module_file_raw).resolve()
        if not module_file.is_file() or module_file.suffix != ".py":
            return None

        result = self._mypy_runner.run_file(module_file)

        return {
            "entrypoint": entrypoint.entrypoint_spec,
            "module_file": str(result.module_file),
            "mypy_result_path": str(result.result_path),
            "mypy_exit_code": result.exit_code,
            "mypy_output": result.output[:4000],
        }

    def _validate_mypy_compatibility(
        self,
        *,
        entrypoint: EntrypointLoadResult,
        mypy_validation: Mapping[str, Any] | None,
    ) -> None:
        _ = entrypoint

        if mypy_validation is None:
            return

        if int(mypy_validation.get("mypy_exit_code", 0) or 0) == 0:
            return

        output = str(mypy_validation.get("mypy_output", ""))

        # mypy may not be installed in some local/runtime environments.
        # Missing mypy should not fail SDK validation unless you decide to make it required.
        if "No module named mypy" in output or "No module named 'mypy'" in output:
            return

        self._sdk_failure(
            reason_code="sdk_protocol_mismatch",
            message="Strategy code failed mypy compatibility validation.",
            details=dict(mypy_validation),
        )

    def _validate_required_methods(
        self,
        *,
        instance: Any,
        entrypoint: EntrypointLoadResult,
    ) -> None:
        for method_name in self._required_methods:
            method = self._resolve_method(
                instance=instance,
                method_name=method_name,
                entrypoint=entrypoint,
            )

            signature = inspect.signature(method)

            if not self._signature_is_compatible(
                method_name=method_name,
                signature=signature,
            ):
                self._sdk_failure(
                    reason_code="sdk_invalid_signature",
                    message="SDK-required method signature is incompatible.",
                    details={
                        "entrypoint": entrypoint.entrypoint_spec,
                        "method": method_name,
                        "signature": str(signature),
                        "expected": self._expected_signature_description(method_name),
                    },
                )

    def _resolve_method(
        self,
        *,
        instance: Any,
        method_name: str,
        entrypoint: EntrypointLoadResult,
    ) -> Any:
        # Function entrypoints satisfy run(context) directly.
        if method_name == "run" and inspect.isfunction(instance):
            return instance

        method = getattr(instance, method_name, None)

        if method is None or not callable(method):
            self._sdk_failure(
                reason_code="sdk_missing_required_method",
                message="SDK-required method is missing.",
                details={
                    "entrypoint": entrypoint.entrypoint_spec,
                    "missing_method": method_name,
                    "resolved_type": type(instance).__name__,
                },
            )

        return method

    def _expected_signature_description(self, method_name: str) -> str:
        if method_name == "run":
            return (
                "legacy run(context): exactly one required positional parameter "
                "(in addition to self on methods), or use a Strategy subclass "
                "with the default validator"
            )

        return f"callable {method_name!r} present (no additional signature checks)"

    def _signature_is_compatible(
        self,
        *,
        method_name: str,
        signature: inspect.Signature,
    ) -> bool:
        if method_name != "run":
            return True

        positional = [
            parameter
            for parameter in signature.parameters.values()
            if parameter.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ]

        required = [
            parameter
            for parameter in positional
            if parameter.default is inspect.Parameter.empty
        ]

        # Legacy run(context), module-level or static-like: one required argument.
        return len(required) == 1

    def _resolve_sdk_marker(
        self,
        *,
        candidate: Any,
        instance: Any,
    ) -> str | None:
        candidate_marker = getattr(candidate, "__strategy_sdk_version__", None)
        if isinstance(candidate_marker, str):
            return candidate_marker

        instance_marker = getattr(instance, "__strategy_sdk_version__", None)
        if isinstance(instance_marker, str):
            return instance_marker

        module_name = getattr(candidate, "__module__", None)
        if isinstance(module_name, str):
            try:
                module = importlib.import_module(module_name)
            except Exception:
                return None

            module_marker = getattr(module, "__strategy_sdk_version__", None)
            if isinstance(module_marker, str):
                return module_marker

        return None

    def _validate_sdk_marker(
        self,
        *,
        marker: str | None,
        entrypoint: EntrypointLoadResult,
        extra_details: Mapping[str, Any] | None = None,
    ) -> None:
        merged_details = dict(extra_details or {})

        if marker is None:
            return

        major_fragment = marker.split(".", 1)[0]

        if not major_fragment.isdigit():
            self._sdk_failure(
                reason_code="sdk_marker_invalid",
                message="SDK version marker is malformed.",
                details={
                    **merged_details,
                    "entrypoint": entrypoint.entrypoint_spec,
                    "sdk_version_marker": marker,
                },
            )

        if int(major_fragment) != self._required_sdk_major:
            self._sdk_failure(
                reason_code="sdk_marker_incompatible",
                message="SDK version marker is incompatible with runtime contract.",
                details={
                    **merged_details,
                    "entrypoint": entrypoint.entrypoint_spec,
                    "sdk_version_marker": marker,
                    "required_sdk_major": self._required_sdk_major,
                },
            )

    def _sdk_failure(
        self,
        *,
        reason_code: str,
        message: str,
        details: Mapping[str, Any],
    ) -> None:
        raise SDKContractFailure(
            reason_code=reason_code,
            message=message,
            retryable=False,
            details=details,
        )