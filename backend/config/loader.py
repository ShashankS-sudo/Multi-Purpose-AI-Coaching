"""Load and validate config.yaml alongside backend/.env."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
import yaml
from dotenv import load_dotenv

from .schema import EngineSettings

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = BACKEND_DIR / "config.yaml"
DEFAULT_ENV_PATH = BACKEND_DIR / ".env"


def load_settings(config_path: Path = DEFAULT_CONFIG_PATH) -> EngineSettings:
    load_dotenv(DEFAULT_ENV_PATH)
    with open(config_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    return EngineSettings(**raw)


@lru_cache(maxsize=1)
def get_settings() -> EngineSettings:
    return load_settings()


def resolve_secret(env_var_name: str | None) -> str | None:
    if not env_var_name:
        return None
    load_dotenv(DEFAULT_ENV_PATH)
    return os.getenv(env_var_name)
