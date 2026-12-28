from __future__ import annotations

import yaml
from pathlib import Path
from pydantic import BaseModel, Field, StringConstraints, ValidationError, field_validator
from typing import Annotated


CONFIG_NAME = "ioc.config.yml"
DEFAULT_VALIDATE_CMD = "g++ -fsyntax-only -Wall -Werror -Iinclude src/*.cpp"
DEFAULT_EXCLUDES = frozenset(["node_modules", ".git", "dist", "build", "venv", ".venv", "__pycache__", "qdrant_storage"])
NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ConfigError(Exception):
    pass


class IocConfig(BaseModel):

    model_config = {"populate_by_name": True, "extra": "ignore"}

    validate_cmds: list[NonEmptyStr] = Field(
            default_factory=lambda: [DEFAULT_VALIDATE_CMD],
            alias="validate",
            min_length=1
        )
    timeout_s: int = Field(default=60, ge=1)
    exclude: frozenset[str] = DEFAULT_EXCLUDES
    git: bool = False

    @field_validator("validate_cmds", mode="before")
    @classmethod
    def _to_list(cls, cmds):
        return [cmds] if isinstance(cmds, str) else cmds

    @field_validator("validate_cmds")
    @classmethod
    def _non_empty(cls, cmds: list[str]) -> list[str]:
        if any(not c.strip() for c in cmds):
            raise ValueError("validate commands must not be empty")
        return cmds


    @field_validator("exclude")
    @classmethod
    def _merge_excludes(cls, exc: frozenset[str]) -> frozenset[str]:
        return DEFAULT_EXCLUDES | exc


def load_config(target: str | Path) -> IocConfig:
    path = Path(target) / CONFIG_NAME
    if not path.is_file():
        raise ConfigError(f"{path}: not found")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        cfg = IocConfig.model_validate(raw)
    except (yaml.YAMLError, ValidationError) as e:
        raise ConfigError(f"{path}: {e}") from e
    return cfg
