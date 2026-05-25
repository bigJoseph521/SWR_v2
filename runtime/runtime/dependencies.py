from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from runtime.domain.enums import RuntimeMode
from runtime.domain.errors import UnsupportedDependencyExpansion
from runtime.events.event_envelope import LifecycleEventEnvelope
from runtime.integration.clock import Clock, build_clock
from runtime.integration.manager_gateway import ManagerGateway
from runtime.integration.risk_gateway import RiskGateway
from runtime.runtime.mode_policy import Capability, get_mode_policy


@dataclass(frozen=True, slots=True)
class RuntimeDependencies:
    clock: Clock
    manager: ManagerGateway
    risk: RiskGateway | None


def build_runtime_dependencies(
    mode: RuntimeMode,
    *,
    manager_client: object,
    runtime_identity: object,
    risk_client: object | None = None,
    on_first_data: Callable[[], None] | None = None,
    on_lifecycle_event: Callable[[LifecycleEventEnvelope], None] | None = None,
    heartbeat_log_enabled: bool = False,
    on_risk_order_intent_result: (
        Callable[[str, dict[str, Any], dict[str, Any]], None] | None
    ) = None,
) -> RuntimeDependencies:
    del on_first_data  # market-data feed marks first data via lifecycle directly
    policy = get_mode_policy(mode)

    if risk_client is not None and Capability.RISK_ORDER_INTENT_EGRESS not in policy.allowed:
        raise UnsupportedDependencyExpansion(
            mode=policy.mode.value,
            dependency="risk_client",
            capability=Capability.RISK_ORDER_INTENT_EGRESS.value,
            reason="dependency_not_allowed_for_mode",
        )

    clock = build_clock(policy)
    manager = ManagerGateway(
        policy,
        manager_client,
        runtime_identity,
        on_event_emitted=on_lifecycle_event,
        heartbeat_log_enabled=heartbeat_log_enabled,
    )

    risk = (
        RiskGateway(
            policy,
            risk_client,
            on_order_intent_result=on_risk_order_intent_result,
        )
        if risk_client is not None
        else None
    )

    deps = RuntimeDependencies(clock=clock, manager=manager, risk=risk)
    return deps
