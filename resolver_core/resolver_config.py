"""Loads config/resolvers.json once and exposes lookup helpers.

resolvers.json describes:
  - data_sources: named connections to csv/json/xml files, how to match a
    single record in them, and what request parameters are required.
  - variables: named placeholder values (e.g. "employee_name"), each backed
    by one data_source + a (possibly dotted/nested) field on the matched
    record.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "resolvers.json"

_config_cache: dict[str, Any] | None = None


def load_config() -> dict[str, Any]:
    """Load (and cache) resolvers.json."""
    global _config_cache
    if _config_cache is None:
        with open(_CONFIG_PATH, encoding="utf-8") as f:
            _config_cache = json.load(f)
    return _config_cache


def get_data_sources() -> dict[str, dict[str, Any]]:
    """Return data sources keyed by their 'code'."""
    return {ds["code"]: ds for ds in load_config().get("data_sources", [])}


def get_variables() -> dict[str, dict[str, Any]]:
    """Return variables keyed by their 'name'."""
    return {v["name"]: v for v in load_config().get("variables", [])}


def get_data_source(code: str) -> dict[str, Any] | None:
    return get_data_sources().get(code)


def get_variable(name: str) -> dict[str, Any] | None:
    return get_variables().get(name)
