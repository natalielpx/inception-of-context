from __future__ import annotations

import subprocess
from typing import NamedTuple

from p1.src.main import TARGET_PATH
from p3.src.config import IocConfig


class ValidationResult(NamedTuple):
    ok: bool
    log: str


def run_validation(cfg: IocConfig) -> ValidationResult:

    for cmd in cfg.validate_cmds:
        try:
            r = subprocess.run(
                    cmd,
                    shell=True,
                    cwd=TARGET_PATH,
                    capture_output=True,
                    text=True,
                    timeout=cfg.timeout_s
                )
        except subprocess.TimeoutExpired:
            return ValidationResult(
                False,
                f"$ {cmd}\ntimed out after {cfg.timeout_s}s"
            )
        if r.returncode != 0:
            return ValidationResult(
                False,
                f"$ {cmd}\n(exit {r.returncode})\n{r.stdout}{r.stderr}"
            )
    return ValidationResult(True, "")