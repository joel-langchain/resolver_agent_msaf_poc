"""Generic record loaders for csv/json/xml data sources described in resolvers.json.

Every data source is read the same conceptual way regardless of file type:
  1. Load all "records" (rows / list items / repeated elements) from the file.
  2. Keep the ones whose fields match the required key/value pairs (built from
     the caller-supplied inputs plus any fixed "arguments" defaults).
  3. Return the first matching record as a flat-ish dict so a (possibly
     dotted) field path can be read off of it.
"""

from __future__ import annotations

import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _resolve_path(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else PROJECT_ROOT / p


def _get_by_dot_path(record: dict[str, Any], dotted_field: str) -> Any:
    value: Any = record
    for part in dotted_field.split("."):
        if isinstance(value, dict):
            value = value.get(part)
        else:
            return None
    return value


def _load_csv_records(path: Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _load_json_records(path: Path, records_path: str | None) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not records_path:
        return data if isinstance(data, list) else [data]
    node: Any = data
    for part in records_path.split("."):
        node = node.get(part, []) if isinstance(node, dict) else None
    return node if isinstance(node, list) else []


def _element_to_dict(element: ET.Element) -> dict[str, Any]:
    record: dict[str, Any] = dict(element.attrib)
    for child in element:
        record[child.tag] = (child.text or "").strip()
    return record


def _load_xml_records(path: Path, records_path: str | None) -> list[dict[str, Any]]:
    tree = ET.parse(path)
    root = tree.getroot()
    tag = records_path or root.tag
    elements = root.findall(f".//{tag}")
    return [_element_to_dict(e) for e in elements]


def _load_all_records(data_source: dict[str, Any]) -> list[dict[str, Any]]:
    source_type = data_source["type"].lower()
    path = _resolve_path(data_source["connection"]["path"])
    records_path = data_source.get("definition", {}).get("records_path")

    if source_type == "csv":
        return _load_csv_records(path)
    if source_type == "json":
        return _load_json_records(path, records_path)
    if source_type == "xml":
        return _load_xml_records(path, records_path)
    raise ValueError(f"Unsupported data source type: {data_source['type']}")


def find_record(data_source: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any] | None:
    """Find the first record matching the data source's match definition.

    `definition.match` maps record_field -> request_param_name. The value for
    each request_param_name is taken from `inputs` if present, otherwise from
    the data source's fixed `arguments` defaults.
    """
    match_def: dict[str, str] = data_source.get("definition", {}).get("match", {})
    arguments: dict[str, Any] = data_source.get("arguments", {})

    required: dict[str, Any] = {}
    for record_field, request_param in match_def.items():
        if request_param in inputs and inputs[request_param] is not None:
            required[record_field] = str(inputs[request_param])
        elif request_param in arguments:
            required[record_field] = str(arguments[request_param])
        else:
            raise ValueError(
                f"Missing required input '{request_param}' for data source "
                f"'{data_source['code']}'"
            )

    for record in _load_all_records(data_source):
        if all(str(record.get(field, "")) == value for field, value in required.items()):
            return record
    return None


def get_field(record: dict[str, Any], field_path: str) -> Any:
    """Read a (possibly dotted, e.g. 'specs.warranty_months') field from a record."""
    return _get_by_dot_path(record, field_path)
