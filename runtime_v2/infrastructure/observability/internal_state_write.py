from __future__ import annotations

import json

from runtime_v2.application.worker.ports import InternalStateWriter


class StdoutInternalStateWriter(InternalStateWriter):
    def write(self, payload: dict[str, object]) -> None:
        print("----------------------------Internal State------------")
        print(
            json.dumps(
                payload,
                separators=(",", ":"),
                ensure_ascii=True,
            )
        )

e