"""Tools exposed to the Microsoft Agent Framework agent.

These are plain, type-hinted, docstring-described Python functions -
agent_framework introspects them to build tool schemas automatically, so no
extra decoration is required.
"""

from __future__ import annotations

import re
from typing import Annotated, Any

from resolver_core import resolver_config
from resolver_core.data_loader import find_record, get_field

_PLACEHOLDER_RE = re.compile(r"\{([a-zA-Z0-9_]+)\}")


def extract_placeholders(
    text: Annotated[str, "The sentence/template that may contain {placeholder} tokens."],
) -> list[str]:
    """Find every {placeholder_name} token in the given text and return the
    distinct variable names found, in order of first appearance, without
    duplicates. Call this first on the user's input sentence to discover
    which named variables need to be resolved.
    """
    seen: list[str] = []
    for match in _PLACEHOLDER_RE.finditer(text):
        name = match.group(1)
        if name not in seen:
            seen.append(name)
    return seen


def list_known_variables() -> list[dict[str, Any]]:
    """List every variable name this system knows how to resolve, along with
    its description, data type, the data source code that backs it, and the
    record field it reads. Use this to understand, for each placeholder
    discovered by extract_placeholders, where its value comes from and what
    lookup steps (see the variable's description) are needed.
    """
    return [
        {
            "name": name,
            "type": v.get("type"),
            "description": v.get("description"),
            "source": v.get("source"),
            "field": v.get("field"),
        }
        for name, v in resolver_config.get_variables().items()
    ]


def list_data_sources() -> list[dict[str, Any]]:
    """List every available data source (backed by a csv, json, or xml file),
    including its description, file type, and the input fields its
    request_schema requires in order to look up a single record (for example
    employee_directory requires 'employee_id'). Use this when a variable's
    description says you need to call a data source directly or when
    performing a chained/two-step lookup.
    """
    return [
        {
            "code": code,
            "type": ds.get("type"),
            "description": ds.get("description"),
            "required_inputs": ds.get("request_schema", {}).get("required", []),
        }
        for code, ds in resolver_config.get_data_sources().items()
    ]


def lookup_source_record(
    source_code: Annotated[
        str, "The data source 'code' to query, e.g. 'employee_directory', 'department_directory', 'product_catalog', 'office_directory'."
    ],
    inputs: Annotated[
        dict[str, str],
        "Key/value pairs for the data source's required input fields, e.g. {'employee_id': 'E102'}.",
    ],
) -> dict[str, Any]:
    """Dynamically look up a single record in a csv, json, or xml data source
    by its code and required input fields, regardless of the underlying file
    format. Returns the full matched record as a flat dict of field names to
    values (nested JSON fields are returned under a nested key, e.g.
    'specs': {'warranty_months': 24}). Returns {'error': ...} if the source is
    unknown, inputs are missing, or no record matches. Use this for every
    lookup step, including intermediate steps of a chained/two-step
    resolution (e.g. employee -> dept_code -> department record).
    """
    data_source = resolver_config.get_data_source(source_code)
    if data_source is None:
        return {"error": f"Unknown data source code: {source_code}"}
    try:
        record = find_record(data_source, inputs)
    except ValueError as exc:
        return {"error": str(exc)}
    if record is None:
        return {"error": f"No record found in '{source_code}' for inputs {inputs}"}
    return record


def get_variable_value(
    variable_name: Annotated[str, "The variable name as returned by list_known_variables, e.g. 'employee_name'."],
    record: Annotated[
        dict[str, Any],
        "The record dict previously returned by lookup_source_record for this variable's data source.",
    ],
) -> Any:
    """Extract a variable's final value from a record already fetched with
    lookup_source_record, following the variable's configured field path
    (which may be dotted/nested, e.g. 'specs.warranty_months'). Call this
    after you have the correct record for the variable's source.
    """
    variable = resolver_config.get_variable(variable_name)
    if variable is None:
        return {"error": f"Unknown variable: {variable_name}"}
    return get_field(record, variable["field"])


def fill_placeholders(
    template: Annotated[str, "The original sentence containing {placeholder} tokens."],
    replacements: Annotated[
        dict[str, str],
        "Map of placeholder variable name to its resolved string value, e.g. {'employee_name': 'Carla Diaz'}.",
    ],
) -> str:
    """Replace every {placeholder} token in the template with its resolved
    value from `replacements` and return the final sentence. Call this last,
    once every placeholder found by extract_placeholders has been resolved.
    """

    def _replace(match: re.Match[str]) -> str:
        name = match.group(1)
        return str(replacements.get(name, match.group(0)))

    return _PLACEHOLDER_RE.sub(_replace, template)
