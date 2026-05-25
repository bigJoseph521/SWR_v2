import datetime

from google.protobuf import empty_pb2 as _empty_pb2
from google.protobuf import struct_pb2 as _struct_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ContractVersion(_message.Message):
    __slots__ = ("schema_version", "compatibility_note")
    SCHEMA_VERSION_FIELD_NUMBER: _ClassVar[int]
    COMPATIBILITY_NOTE_FIELD_NUMBER: _ClassVar[int]
    schema_version: int
    compatibility_note: str
    def __init__(self, schema_version: _Optional[int] = ..., compatibility_note: _Optional[str] = ...) -> None: ...

class StopWorkerRequest(_message.Message):
    __slots__ = ("runtime_id",)
    RUNTIME_ID_FIELD_NUMBER: _ClassVar[int]
    runtime_id: str
    def __init__(self, runtime_id: _Optional[str] = ...) -> None: ...

class StopWorkerResponse(_message.Message):
    __slots__ = ("accepted", "reason_code", "local_state", "message", "accepted_at")
    ACCEPTED_FIELD_NUMBER: _ClassVar[int]
    REASON_CODE_FIELD_NUMBER: _ClassVar[int]
    LOCAL_STATE_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    ACCEPTED_AT_FIELD_NUMBER: _ClassVar[int]
    accepted: bool
    reason_code: str
    local_state: str
    message: str
    accepted_at: _timestamp_pb2.Timestamp
    def __init__(self, accepted: bool = ..., reason_code: _Optional[str] = ..., local_state: _Optional[str] = ..., message: _Optional[str] = ..., accepted_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class HealthCheckRequest(_message.Message):
    __slots__ = ("contract", "correlation_id", "causation_id", "tenant_id", "account_id", "runtime_id", "worker_identity", "launch_attempt", "strategy_version_id", "job_id", "deployment_id")
    CONTRACT_FIELD_NUMBER: _ClassVar[int]
    CORRELATION_ID_FIELD_NUMBER: _ClassVar[int]
    CAUSATION_ID_FIELD_NUMBER: _ClassVar[int]
    TENANT_ID_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_ID_FIELD_NUMBER: _ClassVar[int]
    RUNTIME_ID_FIELD_NUMBER: _ClassVar[int]
    WORKER_IDENTITY_FIELD_NUMBER: _ClassVar[int]
    LAUNCH_ATTEMPT_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    DEPLOYMENT_ID_FIELD_NUMBER: _ClassVar[int]
    contract: ContractVersion
    correlation_id: str
    causation_id: str
    tenant_id: str
    account_id: str
    runtime_id: str
    worker_identity: str
    launch_attempt: int
    strategy_version_id: str
    job_id: str
    deployment_id: str
    def __init__(self, contract: _Optional[_Union[ContractVersion, _Mapping]] = ..., correlation_id: _Optional[str] = ..., causation_id: _Optional[str] = ..., tenant_id: _Optional[str] = ..., account_id: _Optional[str] = ..., runtime_id: _Optional[str] = ..., worker_identity: _Optional[str] = ..., launch_attempt: _Optional[int] = ..., strategy_version_id: _Optional[str] = ..., job_id: _Optional[str] = ..., deployment_id: _Optional[str] = ...) -> None: ...

class HealthCheckResponse(_message.Message):
    __slots__ = ("state",)
    STATE_FIELD_NUMBER: _ClassVar[int]
    state: str
    def __init__(self, state: _Optional[str] = ...) -> None: ...

class Heartbeat(_message.Message):
    __slots__ = ("contract", "event_id", "event_name", "event_version", "producer", "correlation_id", "causation_id", "tenant_id", "account_id", "runtime_id", "worker_identity", "launch_attempt", "strategy_version_id", "occurred_at", "payload")
    CONTRACT_FIELD_NUMBER: _ClassVar[int]
    EVENT_ID_FIELD_NUMBER: _ClassVar[int]
    EVENT_NAME_FIELD_NUMBER: _ClassVar[int]
    EVENT_VERSION_FIELD_NUMBER: _ClassVar[int]
    PRODUCER_FIELD_NUMBER: _ClassVar[int]
    CORRELATION_ID_FIELD_NUMBER: _ClassVar[int]
    CAUSATION_ID_FIELD_NUMBER: _ClassVar[int]
    TENANT_ID_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_ID_FIELD_NUMBER: _ClassVar[int]
    RUNTIME_ID_FIELD_NUMBER: _ClassVar[int]
    WORKER_IDENTITY_FIELD_NUMBER: _ClassVar[int]
    LAUNCH_ATTEMPT_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    OCCURRED_AT_FIELD_NUMBER: _ClassVar[int]
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    contract: ContractVersion
    event_id: str
    event_name: str
    event_version: int
    producer: str
    correlation_id: str
    causation_id: str
    tenant_id: str
    account_id: str
    runtime_id: str
    worker_identity: str
    launch_attempt: int
    strategy_version_id: str
    occurred_at: _timestamp_pb2.Timestamp
    payload: _struct_pb2.Struct
    def __init__(self, contract: _Optional[_Union[ContractVersion, _Mapping]] = ..., event_id: _Optional[str] = ..., event_name: _Optional[str] = ..., event_version: _Optional[int] = ..., producer: _Optional[str] = ..., correlation_id: _Optional[str] = ..., causation_id: _Optional[str] = ..., tenant_id: _Optional[str] = ..., account_id: _Optional[str] = ..., runtime_id: _Optional[str] = ..., worker_identity: _Optional[str] = ..., launch_attempt: _Optional[int] = ..., strategy_version_id: _Optional[str] = ..., occurred_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., payload: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...) -> None: ...

class LaunchSucceeded(_message.Message):
    __slots__ = ("contract", "event_id", "event_name", "event_version", "producer", "correlation_id", "causation_id", "tenant_id", "account_id", "runtime_id", "worker_identity", "launch_attempt", "strategy_version_id", "occurred_at", "payload")
    CONTRACT_FIELD_NUMBER: _ClassVar[int]
    EVENT_ID_FIELD_NUMBER: _ClassVar[int]
    EVENT_NAME_FIELD_NUMBER: _ClassVar[int]
    EVENT_VERSION_FIELD_NUMBER: _ClassVar[int]
    PRODUCER_FIELD_NUMBER: _ClassVar[int]
    CORRELATION_ID_FIELD_NUMBER: _ClassVar[int]
    CAUSATION_ID_FIELD_NUMBER: _ClassVar[int]
    TENANT_ID_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_ID_FIELD_NUMBER: _ClassVar[int]
    RUNTIME_ID_FIELD_NUMBER: _ClassVar[int]
    WORKER_IDENTITY_FIELD_NUMBER: _ClassVar[int]
    LAUNCH_ATTEMPT_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    OCCURRED_AT_FIELD_NUMBER: _ClassVar[int]
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    contract: ContractVersion
    event_id: str
    event_name: str
    event_version: int
    producer: str
    correlation_id: str
    causation_id: str
    tenant_id: str
    account_id: str
    runtime_id: str
    worker_identity: str
    launch_attempt: int
    strategy_version_id: str
    occurred_at: _timestamp_pb2.Timestamp
    payload: _struct_pb2.Struct
    def __init__(self, contract: _Optional[_Union[ContractVersion, _Mapping]] = ..., event_id: _Optional[str] = ..., event_name: _Optional[str] = ..., event_version: _Optional[int] = ..., producer: _Optional[str] = ..., correlation_id: _Optional[str] = ..., causation_id: _Optional[str] = ..., tenant_id: _Optional[str] = ..., account_id: _Optional[str] = ..., runtime_id: _Optional[str] = ..., worker_identity: _Optional[str] = ..., launch_attempt: _Optional[int] = ..., strategy_version_id: _Optional[str] = ..., occurred_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., payload: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...) -> None: ...

class LaunchFailed(_message.Message):
    __slots__ = ("contract", "event_id", "event_name", "event_version", "producer", "correlation_id", "causation_id", "tenant_id", "account_id", "runtime_id", "worker_identity", "launch_attempt", "strategy_version_id", "occurred_at", "payload")
    CONTRACT_FIELD_NUMBER: _ClassVar[int]
    EVENT_ID_FIELD_NUMBER: _ClassVar[int]
    EVENT_NAME_FIELD_NUMBER: _ClassVar[int]
    EVENT_VERSION_FIELD_NUMBER: _ClassVar[int]
    PRODUCER_FIELD_NUMBER: _ClassVar[int]
    CORRELATION_ID_FIELD_NUMBER: _ClassVar[int]
    CAUSATION_ID_FIELD_NUMBER: _ClassVar[int]
    TENANT_ID_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_ID_FIELD_NUMBER: _ClassVar[int]
    RUNTIME_ID_FIELD_NUMBER: _ClassVar[int]
    WORKER_IDENTITY_FIELD_NUMBER: _ClassVar[int]
    LAUNCH_ATTEMPT_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    OCCURRED_AT_FIELD_NUMBER: _ClassVar[int]
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    contract: ContractVersion
    event_id: str
    event_name: str
    event_version: int
    producer: str
    correlation_id: str
    causation_id: str
    tenant_id: str
    account_id: str
    runtime_id: str
    worker_identity: str
    launch_attempt: int
    strategy_version_id: str
    occurred_at: _timestamp_pb2.Timestamp
    payload: _struct_pb2.Struct
    def __init__(self, contract: _Optional[_Union[ContractVersion, _Mapping]] = ..., event_id: _Optional[str] = ..., event_name: _Optional[str] = ..., event_version: _Optional[int] = ..., producer: _Optional[str] = ..., correlation_id: _Optional[str] = ..., causation_id: _Optional[str] = ..., tenant_id: _Optional[str] = ..., account_id: _Optional[str] = ..., runtime_id: _Optional[str] = ..., worker_identity: _Optional[str] = ..., launch_attempt: _Optional[int] = ..., strategy_version_id: _Optional[str] = ..., occurred_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., payload: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...) -> None: ...

class RuntimeDegradedSignal(_message.Message):
    __slots__ = ("contract", "event_id", "event_name", "event_version", "producer", "correlation_id", "causation_id", "tenant_id", "account_id", "runtime_id", "worker_identity", "launch_attempt", "strategy_version_id", "occurred_at", "payload")
    CONTRACT_FIELD_NUMBER: _ClassVar[int]
    EVENT_ID_FIELD_NUMBER: _ClassVar[int]
    EVENT_NAME_FIELD_NUMBER: _ClassVar[int]
    EVENT_VERSION_FIELD_NUMBER: _ClassVar[int]
    PRODUCER_FIELD_NUMBER: _ClassVar[int]
    CORRELATION_ID_FIELD_NUMBER: _ClassVar[int]
    CAUSATION_ID_FIELD_NUMBER: _ClassVar[int]
    TENANT_ID_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_ID_FIELD_NUMBER: _ClassVar[int]
    RUNTIME_ID_FIELD_NUMBER: _ClassVar[int]
    WORKER_IDENTITY_FIELD_NUMBER: _ClassVar[int]
    LAUNCH_ATTEMPT_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    OCCURRED_AT_FIELD_NUMBER: _ClassVar[int]
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    contract: ContractVersion
    event_id: str
    event_name: str
    event_version: int
    producer: str
    correlation_id: str
    causation_id: str
    tenant_id: str
    account_id: str
    runtime_id: str
    worker_identity: str
    launch_attempt: int
    strategy_version_id: str
    occurred_at: _timestamp_pb2.Timestamp
    payload: _struct_pb2.Struct
    def __init__(self, contract: _Optional[_Union[ContractVersion, _Mapping]] = ..., event_id: _Optional[str] = ..., event_name: _Optional[str] = ..., event_version: _Optional[int] = ..., producer: _Optional[str] = ..., correlation_id: _Optional[str] = ..., causation_id: _Optional[str] = ..., tenant_id: _Optional[str] = ..., account_id: _Optional[str] = ..., runtime_id: _Optional[str] = ..., worker_identity: _Optional[str] = ..., launch_attempt: _Optional[int] = ..., strategy_version_id: _Optional[str] = ..., occurred_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., payload: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...) -> None: ...

class TerminationReported(_message.Message):
    __slots__ = ("contract", "event_id", "event_name", "event_version", "producer", "correlation_id", "causation_id", "tenant_id", "account_id", "runtime_id", "worker_identity", "launch_attempt", "strategy_version_id", "occurred_at", "payload")
    CONTRACT_FIELD_NUMBER: _ClassVar[int]
    EVENT_ID_FIELD_NUMBER: _ClassVar[int]
    EVENT_NAME_FIELD_NUMBER: _ClassVar[int]
    EVENT_VERSION_FIELD_NUMBER: _ClassVar[int]
    PRODUCER_FIELD_NUMBER: _ClassVar[int]
    CORRELATION_ID_FIELD_NUMBER: _ClassVar[int]
    CAUSATION_ID_FIELD_NUMBER: _ClassVar[int]
    TENANT_ID_FIELD_NUMBER: _ClassVar[int]
    ACCOUNT_ID_FIELD_NUMBER: _ClassVar[int]
    RUNTIME_ID_FIELD_NUMBER: _ClassVar[int]
    WORKER_IDENTITY_FIELD_NUMBER: _ClassVar[int]
    LAUNCH_ATTEMPT_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    OCCURRED_AT_FIELD_NUMBER: _ClassVar[int]
    PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    contract: ContractVersion
    event_id: str
    event_name: str
    event_version: int
    producer: str
    correlation_id: str
    causation_id: str
    tenant_id: str
    account_id: str
    runtime_id: str
    worker_identity: str
    launch_attempt: int
    strategy_version_id: str
    occurred_at: _timestamp_pb2.Timestamp
    payload: _struct_pb2.Struct
    def __init__(self, contract: _Optional[_Union[ContractVersion, _Mapping]] = ..., event_id: _Optional[str] = ..., event_name: _Optional[str] = ..., event_version: _Optional[int] = ..., producer: _Optional[str] = ..., correlation_id: _Optional[str] = ..., causation_id: _Optional[str] = ..., tenant_id: _Optional[str] = ..., account_id: _Optional[str] = ..., runtime_id: _Optional[str] = ..., worker_identity: _Optional[str] = ..., launch_attempt: _Optional[int] = ..., strategy_version_id: _Optional[str] = ..., occurred_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., payload: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...) -> None: ...
