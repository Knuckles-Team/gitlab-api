"""CONN-GITLAB-API-R009: every person-lifecycle write declares its effect.

The bound proof enumerates the SERVED tools: the connector is built offline
and the person-lifecycle tools of the users/groups mixin are listed, then
checked against the effect table below — each write gated by its
``destructive_operation`` declaration, the read left a read. The table is
keyed by served name and completeness is checked in both directions against
the mixin surface, so a tool added to the mixin without an entry fails the
enumeration. A write that names no destructive token (ensure, set) is gated
by its declaration and the owner-approval manifest, never by its name.
"""

from __future__ import annotations

import asyncio

import pytest
from scion_sdk.mcp.destructive import is_declared_destructive

from gitlab_api.api.api_client_users_groups import GitLabApiUsersGroups
from gitlab_api.api_client import Api

PACKAGE = "gitlab_api"

#: The served tool name prefix: every Api method is served as
#: ``gitlab_<method>``.
TOOL_PREFIX = "gitlab"

#: The effect every served person-lifecycle tool must carry, by served name:
#: a gated write declares the destructive effect, a read stays a read.
EFFECTS: dict[str, str] = {
    "gitlab_find_user": "read",
    "gitlab_ensure_federated_user": "write",
    "gitlab_set_user_state": "write",
    "gitlab_set_member": "write",
}

#: The served tools that predate the person lifecycle: the group and
#: deploy-token operations the same mixin served before row R009. A public
#: method added to the mixin without an entry in EFFECTS serves a tool that
#: is in neither set, and the enumeration test fails.
PREEXISTING_SURFACE = frozenset(
    {
        "gitlab_create_group_deploy_token",
        "gitlab_create_user",
        "gitlab_delete_group_deploy_token",
        "gitlab_delete_user",
        "gitlab_edit_group",
        "gitlab_edit_group_level_rule",
        "gitlab_get_group",
        "gitlab_get_group_deploy_token",
        "gitlab_get_group_deploy_tokens",
        "gitlab_get_group_descendant_groups",
        "gitlab_get_group_level_rule",
        "gitlab_get_group_members",
        "gitlab_get_group_releases",
        "gitlab_get_group_subgroups",
        "gitlab_get_groups",
        "gitlab_get_namespace",
        "gitlab_get_namespaces",
        "gitlab_get_user",
        "gitlab_get_users",
        "gitlab_update_user",
    }
)


def _lifecycle_surface() -> set[str]:
    """The served tool names the person-lifecycle methods map to.

    Every public method of the users/groups mixin is served as one tool;
    the lifecycle surface is the served set minus the pre-existing group
    and deploy-token tools, so a new method shows up here before it can
    slip past the effect table.
    """
    methods = {
        name
        for name, value in vars(GitLabApiUsersGroups).items()
        if not name.startswith("_") and callable(value)
    }
    return {f"{TOOL_PREFIX}_{method}" for method in methods} - PREEXISTING_SURFACE


@pytest.fixture(scope="module")
def served() -> dict[str, object]:
    """The tools the connector serves, by served name, from an offline build."""
    from scion_sdk.connector import build_server

    async def _listed():
        _, mcp = build_server(
            PACKAGE, command_args=["--transport", "stdio", "--auth-type", "none"]
        )
        tools = {t.name: t for t in await mcp.list_tools()}
        return tools

    return asyncio.run(_listed())


# spec: CONN-GITLAB-API-R009
def test_the_served_person_lifecycle_surface_is_the_effect_table():
    served_lifecycle = _lifecycle_surface()
    assert served_lifecycle == set(EFFECTS)


# spec: CONN-GITLAB-API-R009
def test_every_served_person_lifecycle_tool_carries_its_declared_effect(served):
    for name in sorted(_lifecycle_surface()):
        assert name in served, name
        annotations = served[name].annotations
        method = getattr(Api, name.removeprefix(f"{TOOL_PREFIX}_"))
        if EFFECTS[name] == "write":
            assert annotations.read_only_hint is False
            assert annotations.destructive_hint is True
            assert is_declared_destructive(method) is True
        else:
            assert annotations.read_only_hint is True
            assert annotations.destructive_hint is False
            assert is_declared_destructive(method) is False
