"""A dry run asked for in the wrong place is refused, never run.

Three served tools take a ``dry_run`` parameter. A caller who writes the key into
a free body instead, or passes it to a tool without one, expects that nothing
changes. Such a call is refused before any request.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from typing import Any

from fastmcp.exceptions import ToolError
from fastmcp.server.middleware import Middleware, MiddlewareContext

PARAMETER = "dry_run"
#: The SDK's argument that carries further parameters as JSON text.
_PARAMS_JSON = "params_json"
#: The keys of these maps are names the caller chose (CI and GraphQL variables),
#: not options of the request.
_CALLER_NAMES = frozenset({"variables", "job_variable_attributes"})


def is_dry_run_key(key: Any) -> bool:
    """Whether ``key`` is a spelling of ``dry_run``."""
    return str(key).replace("_", "").replace("-", "").casefold() == "dryrun"


def misplaced(value: Any, path: str = "") -> Iterator[str]:
    """The path of every dry-run key at any depth of ``value``."""
    if isinstance(value, Mapping):
        for key, inner in value.items():
            here = f"{path}.{key}" if path else str(key)
            if is_dry_run_key(key):
                yield here
            elif key not in _CALLER_NAMES:
                yield from misplaced(inner, here)
    elif isinstance(value, list | tuple):
        for index, inner in enumerate(value):
            yield from misplaced(inner, f"{path}[{index}]")


def message(where: str, *, offered: bool) -> str:
    """The refusal text: the right parameter, or that there is none."""
    advice = (
        f"Pass the {PARAMETER} parameter of this tool instead."
        if offered
        else "This tool has no dry run."
    )
    return f"DRY_RUN_MISPLACED: {where} is refused and nothing was sent. {advice}"


def _decoded(name: str, value: Any, schema: Mapping[str, Any]) -> Any:
    """``value``, with JSON text decoded where the tool reads it as JSON."""
    if not isinstance(value, str):
        return value
    if name != _PARAMS_JSON and '"object"' not in json.dumps(schema):
        return value
    try:
        return json.loads(value)
    except ValueError:
        return value


class DryRunPlacement(Middleware):
    """Refuses a call that asks for a dry run anywhere but in the parameter."""

    # Row: CONN-GITLAB-API-R011
    async def on_call_tool(
        self, context: MiddlewareContext[Any], call_next: Any
    ) -> Any:
        arguments = context.message.arguments or {}
        served = context.fastmcp_context
        tool = await served.fastmcp.get_tool(context.message.name) if served else None
        declared = tool.parameters.get("properties", {}) if tool else {}
        offered = PARAMETER in declared
        checked = {
            name: _decoded(name, value, declared.get(name, {}))
            for name, value in arguments.items()
            if not (offered and name == PARAMETER)
        }
        for where in misplaced(checked):
            raise ToolError(message(where, offered=offered))
        return await call_next(context)


def register_dry_run_placement(context: Any) -> None:
    """Add the check to the served connector."""
    context.server.add_middleware(DryRunPlacement())
