from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class MypyValidationResult:
    module_file: Path
    result_path: Path
    exit_code: int
    output: str


class MypyRunner:
    """
    Runs mypy against one Python source file.

    Infrastructure owns subprocess execution. Application should not know how mypy runs.
    """

    _MYPY_BASE_ARGS: tuple[str, ...] = (
        "--disable-error-code=import-untyped",
        "--follow-imports=silent",
    )

    def __init__(self, *, project_root: Path, result_path: Path) -> None:
        self._project_root = project_root
        self._result_path = result_path

    def result_path_for(self, target: Path) -> Path:
        _ = target
        return self._result_path

    def run_file(self, target: Path) -> MypyValidationResult:
        target = target.expanduser().resolve()
        result_path = self.result_path_for(target)

        if not target.is_file():
            output = f"Error: not a file: {target}\n"
            result_path.write_text(output, encoding="utf-8")
            return MypyValidationResult(
                module_file=target,
                result_path=result_path,
                exit_code=1,
                output=output,
            )

        proc = subprocess.run(
            [sys.executable, "-m", "mypy", *self._MYPY_BASE_ARGS, str(target)],
            capture_output=True,
            text=True,
            cwd=str(self._project_root),
            check=False,
        )

        output = (proc.stdout or "") + (proc.stderr or "")
        result_path.write_text(output, encoding="utf-8")

        return MypyValidationResult(
            module_file=target,
            result_path=result_path,
            exit_code=proc.returncode,
            output=output,
        )