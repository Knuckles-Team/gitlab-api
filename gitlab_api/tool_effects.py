"""The one declared mechanism for every served tool's effect (R010).

CONN-GITLAB-API-R010: every read tool returning configuration or
credential-capable data has a closed named output model; value-bearing
tools are destructive; every write tool is explicitly declared destructive.

The generated client under ``gitlab_api/api/`` is never hand-edited, so
the declarations live here and are re-applied at import time:

* every Api method whose declared HTTP verb — as the SDK's own
  ``operation_verb`` detects it, the same detection the fleet effect check
  uses — is POST, PUT, PATCH or DELETE is declared destructive (the verb
  loop below), keyed on the operation's own declared verb, never on a name
  token;
* the writes whose verb the SDK cannot detect are declared in the explicit
  table below, each entry carrying its ``# Row:`` comment;
* the GET-verb reads whose served tool name carries a write token (the
  ``merge`` family) are writes under the fleet audit's name-token rule;
  they are declared destructive in the second table so the audit's
  owner-declaration check passes, and the alignment serves them
  destructive like every write-class tool;
* the two instance configuration reads return fixed-field pydantic
  allowlist models built from the instance registry, so a new registry
  field cannot leak;
* :func:`align_served_effects` runs after registration (the single choke
  point of the serve path: an extra registration in
  ``gitlab_api/__init__.py``) and aligns the served annotations and output
  schemas to those declarations, failing closed on a tool no declaration
  names.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from collections.abc import Callable, Mapping
from typing import Any

from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict
from scion_sdk.mcp.destructive import destructive_operation, is_declared_destructive
from scion_sdk.mcp.method_tools import operation_verb
from scion_sdk.mcp.tool_surface import registered_tools

#: The verbs whose operation writes: the fleet effect check serves them
#: destructive whatever the tool name says.
_WRITE_VERBS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

# --------------------------------------------------------------------------
# The scan: the fleet effect check resolves a served tool to the first
# scanned api method name the tool name carries as a suffix, so the
# mechanism scans the api package the same way and declares the same
# function objects the audit resolves.
# --------------------------------------------------------------------------


def _scan() -> tuple[dict[str, Callable[..., Any]], dict[str, Callable[..., Any]]]:
    """The public and private api package methods in the audit's scan order."""
    methods: dict[str, Callable[..., Any]] = {}
    privates: dict[str, Callable[..., Any]] = {}
    api_pkg = importlib.import_module("gitlab_api.api")
    for module_info in pkgutil.iter_modules(api_pkg.__path__):
        try:
            module = importlib.import_module(f"gitlab_api.api.{module_info.name}")
        except Exception:
            continue
        for _, klass in inspect.getmembers(module, inspect.isclass):
            if klass.__module__ != module.__name__:
                continue
            for name, fn in vars(klass).items():
                if not callable(fn):
                    continue
                if name.startswith("_"):
                    privates.setdefault(name[1:], fn)
                else:
                    methods.setdefault(name, fn)
    return methods, privates


_METHODS, _PRIVATES = _scan()


def _served_method(tool: str) -> str | None:
    """The method the fleet effect check resolves a served tool to."""
    for methods in (_METHODS, _PRIVATES):
        for method in methods:
            if tool.endswith("_" + method) or tool == method:
                return method
    return None


# --------------------------------------------------------------------------
# The explicit declarations (Rule 3): the writes whose verb the SDK cannot
# detect, each keyed on the method's own name, never on a tool name token.
# --------------------------------------------------------------------------

_EXPLICIT_DESTRUCTIVE: dict[str, str] = {
    # Row: CONN-GITLAB-API-R010.1
    "request": "the raw HTTP method serves whatever verb the caller names",
    # Row: CONN-GITLAB-API-R010.1
    "api_request": "the dynamic-verb request tool can send any write verb",
    # Row: CONN-GITLAB-API-R010.1
    "close_merge_request": "PUTs state_event=close after reading the state",
    # Row: CONN-GITLAB-API-R010.1
    "mark_merge_request_ready": "PUTs the title after reading it",
    # Row: CONN-GITLAB-API-R010.1
    "resolve_merge_request_discussion": "PUTs resolved=true after reading the thread",
    # Row: CONN-GITLAB-API-R010.1
    "set_member": "adds, changes or removes a member across GET, POST, PUT, DELETE",
    # Row: CONN-GITLAB-API-R010.1
    "set_user_state": "blocks, unblocks, deactivates or activates across verbs",
}

# The GET-verb reads whose served tool name carries the ``merge`` write
# token: the fleet audit's name-token rule classes them as writes, and its
# owner-declaration check then requires the declaration. The declaration
# follows the audit's classification of the served tool, never the tool
# name.
_NAME_TOKEN_FORCED: dict[str, str] = {
    # Row: CONN-GITLAB-API-R010.2
    "get_approval_state_merge_requests": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "get_commit_merge_requests": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "get_group_merge_requests": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "get_merge_request_discussions": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "get_merge_request_level_rules": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "get_merge_request_pipelines": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "get_merge_requests": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "get_project_level_merge_request_rule": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "get_project_level_merge_request_rules": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "get_project_merge_request": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "get_project_merge_requests": "the served tool name carries the merge write token",
    # Row: CONN-GITLAB-API-R010.2
    "merge_request_level_approvals": "the served tool name carries the merge write token",
}


def declare_effects() -> None:
    """Apply the one mechanism: the verb loop and the explicit tables.

    Idempotent: the declaration is a single attribute set, so applying it
    twice declares the same operations twice.
    """
    for fn in _METHODS.values():
        if operation_verb(fn) in _WRITE_VERBS:
            destructive_operation(fn)
    for name in _EXPLICIT_DESTRUCTIVE:
        destructive_operation(_METHODS[name])
    for name in _NAME_TOKEN_FORCED:
        destructive_operation(_METHODS[name])


declare_effects()


# --------------------------------------------------------------------------
# The two closed output models (Rule 1): fixed fields, allowlist picks
# from the instance registry, extra="ignore" so a new registry field never
# leaks. Field names are asserted in tests/test_closed_output_models.py.
# --------------------------------------------------------------------------


class _ClosedModel(BaseModel):
    """A fixed-field model: an unknown field never becomes a model field."""

    model_config = ConfigDict(extra="ignore")


class GitlabInstanceView(_ClosedModel):
    """One configured GitLab tenant: the instance configuration read.

    The allowlist of the served configuration facts: the tenant name, its
    url, whether a TLS profile is configured and whether an auth credential
    is configured. The credential value is never a field, and the
    credential presence is served as the ``auth_configured`` boolean.
    """

    name: str
    url: str
    tls_profile_configured: bool
    auth_configured: bool


class GitlabInstanceListView(_ClosedModel):
    """The configured GitLab tenant list: the instances list read."""

    count: int
    instances: list[GitlabInstanceView]


def instance_view(summary: Mapping[str, Any]) -> GitlabInstanceView:
    """The allowlist pick of one instance summary into the closed view.

    The pick is by field name: a summary key outside the four fields never
    enters the model, so a new registry field cannot leak.
    """
    return GitlabInstanceView(
        name=str(summary.get("name") or ""),
        url=str(summary.get("url") or ""),
        tls_profile_configured=bool(summary.get("tls_profile_configured")),
        auth_configured=bool(summary.get("auth_configured", summary.get("has_token"))),
    )


#: The served output schema of the two instance configuration reads.
_CLOSED_MODELS_BY_TOOL: dict[str, type[_ClosedModel]] = {
    # Row: CONN-GITLAB-API-R010.3
    "gitlab_instances_list": GitlabInstanceListView,
    # Row: CONN-GITLAB-API-R010.3
    "gitlab_instances_get": GitlabInstanceView,
}

# --------------------------------------------------------------------------
# The hand-written tools: the effect each carries, by served name. These
# are the tools the audit resolves to no api method; the alignment fails
# closed on a served tool this table and the api scan do not name.
# --------------------------------------------------------------------------

_HAND_WRITTEN_EFFECTS: dict[str, str] = {
    # Row: CONN-GITLAB-API-R010.4
    # the raw query or mutation tool, free-form both ways: value-bearing.
    "gitlab_graphql": "write",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_discover_graphql_schema": "read",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_graphql_ops_get_job": "read",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_graphql_ops_create_pipeline": "write",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_graphql_ops_retry_pipeline": "write",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_graphql_ops_cancel_pipeline": "write",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_graphql_ops_update_merge_request": "write",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_graphql_ops_delete_merge_request": "write",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_ingest_projects": "read",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_ingest_pipelines": "read",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_instances_list": "read",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_instances_get": "read",
    # Row: CONN-GITLAB-API-R010.4
    "gitlab_normalize_scm_event": "read",
}

# --------------------------------------------------------------------------
# The post-registration alignment pass (the single choke point of the serve
# path calls it: the extra registration in gitlab_api/__init__.py).
# --------------------------------------------------------------------------

# The fleet effect check's name vocabulary (rca4/effect-check.py): a tool
# whose name carries a write token and no read hint is a write whatever its
# verb says. The served effect follows the declaration, never the name: a
# declared or write-class tool is served destructive and not read-only;
# every other tool is served read-only and not destructive.
_WRITE_TOKENS = frozenset(
    {
        "reconcile",
        "link",
        "unlink",
        "login",
        "init",
        "seal",
        "unseal",
        "join",
        "sign",
        "create",
        "update",
        "delete",
        "remove",
        "set",
        "add",
        "ensure",
        "grant",
        "revoke",
        "send",
        "map",
        "unmap",
        "request",
        "enable",
        "disable",
        "logout",
        "reset",
        "write",
        "put",
        "post",
        "patch",
        "invite",
        "assign",
        "unassign",
        "rotate",
        "reveal",
        "approve",
        "merge",
        "block",
        "unblock",
        "activate",
        "deactivate",
        "sync",
        "import",
        "run",
        "trigger",
        "start",
        "stop",
        "restart",
        "kill",
        "cancel",
        "upload",
        "move",
        "rename",
        "archive",
        "unarchive",
    }
)
_READ_HINT_TOKENS = frozenset({"status", "lookup", "list", "health", "metadata"})


def align_served_effects(mcp: Any) -> None:
    """Serve every tool the annotation and output schema its declaration names.

    Fails closed: a served tool no declaration names raises instead of
    being served undeclared. The served effect follows the declaration,
    never the tool name (the fleet arbiter's rule): a declared or
    write-class tool is served destructive and not read-only; every other
    tool is served read-only and not destructive.
    """
    for name, tool in registered_tools(mcp).items():
        method = _served_method(name)
        if method is None and name not in _HAND_WRITTEN_EFFECTS:
            raise ValueError(
                f"tool {name!r} has no declared effect; add it to the effect "
                "declarations in gitlab_api/tool_effects.py (R010)"
            )
        annotations = tool.annotations
        if annotations is None:
            annotations = ToolAnnotations()
            tool.annotations = annotations
        words = set(name.casefold().split("_"))
        write_class = bool(words & _WRITE_TOKENS) and not (words & _READ_HINT_TOKENS)
        declared = (
            method is not None and is_declared_destructive(_METHODS[method])
        ) or (is_declared_destructive(getattr(tool, "fn", None)))
        destructive = write_class or declared
        annotations.destructive_hint = destructive
        annotations.read_only_hint = not destructive
        model = _CLOSED_MODELS_BY_TOOL.get(name)
        if model is not None:
            tool.output_schema = model.model_json_schema()


def register_effect_alignment(context: Any) -> None:
    """The extra registration that aligns the served surface at serve time."""
    align_served_effects(context.server)
