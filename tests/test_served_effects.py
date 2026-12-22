"""R010: every served tool carries the effect its declaration names.

The gitlab-mcp surface gains one declared mechanism for every write
(CONN-GITLAB-API-R010.1: an import-time verb loop over the api package
plus an explicit table for the writes whose verb the SDK cannot detect)
and a post-registration alignment that serves every tool the binary
annotation its declaration names (CONN-GITLAB-API-R010.2). The table
below enumerates the whole served surface — every tool, keyed by served
name — and fails on a tool the table does not name, in either direction.
The served effect follows the declaration, never the tool name: a
declared or write-class tool is served destructive and not read-only,
every other tool is served read-only and not destructive.
"""

from __future__ import annotations

import asyncio
import importlib
import inspect
import pkgutil

import pytest
from scion_sdk.mcp.destructive import is_declared_destructive
from scion_sdk.mcp.method_tools import operation_verb
from scion_sdk.mcp.tool_surface import registered_tools

import gitlab_api.tool_effects as tool_effects

PACKAGE = "gitlab_api"

#: The verbs whose operation writes: the fleet effect check serves them
#: destructive whatever the tool name says.
_WRITE_VERBS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

#: The writes whose verb the SDK cannot detect, declared by the explicit
#: table in gitlab_api/tool_effects.py (R010.1): the raw HTTP method, the
#: dynamic-verb request, the three merge-request writes that read before
#: they write, and the two person-lifecycle writes that span verbs.
EXPLICIT_WRITES: tuple[str, ...] = (
    "api_request",
    "close_merge_request",
    "mark_merge_request_ready",
    "resolve_merge_request_discussion",
    "request",
    "set_member",
    "set_user_state",
)

#: The hand-written tools (R010.4): the served writes carry the SDK
#: destructive marker on the served function itself; the served reads are
#: read-only with an explicit annotation.
HAND_WRITTEN_WRITES: tuple[str, ...] = (
    "gitlab_graphql",
    "gitlab_graphql_ops_cancel_pipeline",
    "gitlab_graphql_ops_create_pipeline",
    "gitlab_graphql_ops_delete_merge_request",
    "gitlab_graphql_ops_retry_pipeline",
    "gitlab_graphql_ops_update_merge_request",
)
HAND_WRITTEN_READS: tuple[str, ...] = (
    "gitlab_discover_graphql_schema",
    "gitlab_graphql_ops_get_job",
    "gitlab_ingest_pipelines",
    "gitlab_ingest_projects",
    "gitlab_instances_get",
    "gitlab_instances_list",
    "gitlab_normalize_scm_event",
)

#: The effect every served tool carries, by served name: the whole served
#: surface, enumerated. A served tool with no entry here fails
#: test_the_served_surface_table_is_complete; a served annotation that
#: disagrees with its entry fails
#: test_every_served_tool_matches_its_declared_effect.
EFFECTS: dict[str, str] = {
    "gitlab_accept_merge_request": "write",
    "gitlab_api_request": "write",
    "gitlab_approve_merge_request": "write",
    "gitlab_archive_project": "write",
    "gitlab_cancel_merge_when_pipeline_succeeds": "write",
    "gitlab_cancel_project_job": "write",
    "gitlab_cherry_pick_commit": "write",
    "gitlab_close_merge_request": "write",
    "gitlab_create_branch": "write",
    "gitlab_create_commit": "write",
    "gitlab_create_commit_comment": "write",
    "gitlab_create_environment": "write",
    "gitlab_create_epic": "write",
    "gitlab_create_group_deploy_token": "write",
    "gitlab_create_issue": "write",
    "gitlab_create_label": "write",
    "gitlab_create_merge_request": "write",
    "gitlab_create_merge_request_discussion_note": "write",
    "gitlab_create_milestone": "write",
    "gitlab_create_note": "write",
    "gitlab_create_pipeline_schedule": "write",
    "gitlab_create_pipeline_schedule_variable": "write",
    "gitlab_create_project": "write",
    "gitlab_create_project_deploy_token": "write",
    "gitlab_create_project_level_rule": "write",
    "gitlab_create_release": "write",
    "gitlab_create_release_evidence": "write",
    "gitlab_create_snippet": "write",
    "gitlab_create_tag": "write",
    "gitlab_create_user": "write",
    "gitlab_create_wiki_page": "write",
    "gitlab_delete_branch": "write",
    "gitlab_delete_environment": "write",
    "gitlab_delete_epic": "write",
    "gitlab_delete_group_deploy_token": "write",
    "gitlab_delete_issue": "write",
    "gitlab_delete_label": "write",
    "gitlab_delete_merged_branches": "write",
    "gitlab_delete_milestone": "write",
    "gitlab_delete_note": "write",
    "gitlab_delete_pipeline_schedule": "write",
    "gitlab_delete_pipeline_schedule_variable": "write",
    "gitlab_delete_project": "write",
    "gitlab_delete_project_deploy_token": "write",
    "gitlab_delete_project_level_rule": "write",
    "gitlab_delete_project_runner": "write",
    "gitlab_delete_release": "write",
    "gitlab_delete_runner": "write",
    "gitlab_delete_shared_project_link": "write",
    "gitlab_delete_snippet": "write",
    "gitlab_delete_stopped_environments": "write",
    "gitlab_delete_tag": "write",
    "gitlab_delete_user": "write",
    "gitlab_delete_wiki_page": "write",
    "gitlab_discover_graphql_schema": "read",
    "gitlab_download_release_asset": "read",
    "gitlab_download_repository_package": "read",
    "gitlab_edit_group": "write",
    "gitlab_edit_group_level_rule": "write",
    "gitlab_edit_pipeline_schedule": "write",
    "gitlab_edit_project": "write",
    "gitlab_edit_project_level_rule": "write",
    "gitlab_enable_project_runner": "write",
    "gitlab_ensure_federated_user": "write",
    "gitlab_erase_project_job": "write",
    "gitlab_find_user": "read",
    "gitlab_get_approval_state_merge_requests": "write",
    "gitlab_get_branch": "read",
    "gitlab_get_branches": "read",
    "gitlab_get_commit": "read",
    "gitlab_get_commit_comments": "read",
    "gitlab_get_commit_diff": "read",
    "gitlab_get_commit_discussions": "read",
    "gitlab_get_commit_gpg_signature": "read",
    "gitlab_get_commit_merge_requests": "write",
    "gitlab_get_commit_references": "read",
    "gitlab_get_commit_statuses": "read",
    "gitlab_get_commits": "read",
    "gitlab_get_deploy_tokens": "read",
    "gitlab_get_environment": "read",
    "gitlab_get_environments": "read",
    "gitlab_get_epic": "read",
    "gitlab_get_epics": "read",
    "gitlab_get_group": "read",
    "gitlab_get_group_deploy_token": "read",
    "gitlab_get_group_deploy_tokens": "read",
    "gitlab_get_group_descendant_groups": "read",
    "gitlab_get_group_issues": "read",
    "gitlab_get_group_level_rule": "read",
    "gitlab_get_group_members": "read",
    "gitlab_get_group_merge_requests": "write",
    "gitlab_get_group_projects": "read",
    "gitlab_get_group_releases": "read",
    "gitlab_get_group_runners": "read",
    "gitlab_get_group_subgroups": "read",
    "gitlab_get_groups": "read",
    "gitlab_get_issue": "read",
    "gitlab_get_issues": "read",
    "gitlab_get_label": "read",
    "gitlab_get_labels": "read",
    "gitlab_get_latest_release": "read",
    "gitlab_get_latest_release_asset": "read",
    "gitlab_get_latest_release_evidence": "read",
    "gitlab_get_merge_request_discussions": "write",
    "gitlab_get_merge_request_level_rules": "write",
    "gitlab_get_merge_request_pipelines": "write",
    "gitlab_get_merge_requests": "write",
    "gitlab_get_milestone": "read",
    "gitlab_get_milestones": "read",
    "gitlab_get_namespace": "read",
    "gitlab_get_namespaces": "read",
    "gitlab_get_nested_projects_by_group": "read",
    "gitlab_get_note": "read",
    "gitlab_get_notes": "read",
    "gitlab_get_pipeline": "read",
    "gitlab_get_pipeline_jobs": "read",
    "gitlab_get_pipeline_schedule": "read",
    "gitlab_get_pipeline_schedules": "read",
    "gitlab_get_pipelines": "read",
    "gitlab_get_pipelines_triggered_from_schedule": "read",
    "gitlab_get_project": "read",
    "gitlab_get_project_contributors": "read",
    "gitlab_get_project_dependencies": "read",
    "gitlab_get_project_deploy_token": "read",
    "gitlab_get_project_deploy_tokens": "read",
    "gitlab_get_project_groups": "read",
    "gitlab_get_project_job": "read",
    "gitlab_get_project_job_log": "read",
    "gitlab_get_project_jobs": "read",
    "gitlab_get_project_level_merge_request_rule": "write",
    "gitlab_get_project_level_merge_request_rules": "write",
    "gitlab_get_project_level_rule": "read",
    "gitlab_get_project_members": "read",
    "gitlab_get_project_merge_request": "write",
    "gitlab_get_project_merge_requests": "write",
    "gitlab_get_project_runners": "read",
    "gitlab_get_project_statistics": "read",
    "gitlab_get_project_vulnerabilities": "read",
    "gitlab_get_projects": "read",
    "gitlab_get_protected_branch": "read",
    "gitlab_get_protected_branches": "read",
    "gitlab_get_protected_environment": "read",
    "gitlab_get_protected_environments": "read",
    "gitlab_get_protected_tag": "read",
    "gitlab_get_protected_tags": "read",
    "gitlab_get_release_by_tag": "read",
    "gitlab_get_releases": "read",
    "gitlab_get_repository_packages": "read",
    "gitlab_get_runner": "read",
    "gitlab_get_runner_jobs": "read",
    "gitlab_get_runners": "read",
    "gitlab_get_snippet": "read",
    "gitlab_get_snippets": "read",
    "gitlab_get_tag": "read",
    "gitlab_get_tags": "read",
    "gitlab_get_user": "read",
    "gitlab_get_users": "read",
    "gitlab_get_vulnerability": "read",
    "gitlab_get_wiki_list": "read",
    "gitlab_get_wiki_page": "read",
    "gitlab_graphql": "write",
    "gitlab_graphql_ops_cancel_pipeline": "write",
    "gitlab_graphql_ops_create_pipeline": "write",
    "gitlab_graphql_ops_delete_merge_request": "write",
    "gitlab_graphql_ops_get_job": "read",
    "gitlab_graphql_ops_retry_pipeline": "write",
    "gitlab_graphql_ops_update_merge_request": "write",
    "gitlab_ingest_pipelines": "read",
    "gitlab_ingest_projects": "read",
    "gitlab_instances_get": "read",
    "gitlab_instances_list": "read",
    "gitlab_mark_merge_request_ready": "write",
    "gitlab_merge_request_level_approvals": "write",
    "gitlab_normalize_scm_event": "read",
    "gitlab_pause_runner": "write",
    "gitlab_post_build_status_to_commit": "write",
    "gitlab_protect_branch": "write",
    "gitlab_protect_environment": "write",
    "gitlab_protect_tag": "write",
    "gitlab_publish_repository_package": "write",
    "gitlab_register_new_runner": "write",
    "gitlab_require_code_owner_approvals_single_branch": "write",
    "gitlab_reset_gitlab_runner_token": "write",
    "gitlab_reset_group_runner_token": "write",
    "gitlab_reset_project_runner_token": "write",
    "gitlab_reset_token": "write",
    "gitlab_resolve_merge_request_discussion": "write",
    "gitlab_retry_project_job": "write",
    "gitlab_revert_commit": "write",
    "gitlab_run_pipeline": "write",
    "gitlab_run_pipeline_schedule": "write",
    "gitlab_run_project_job": "write",
    "gitlab_set_member": "write",
    "gitlab_set_merge_request_auto_merge": "write",
    "gitlab_set_user_state": "write",
    "gitlab_share_project": "write",
    "gitlab_stop_environment": "write",
    "gitlab_stop_stale_environments": "write",
    "gitlab_take_pipeline_schedule_ownership": "write",
    "gitlab_unapprove_merge_request": "write",
    "gitlab_unarchive_project": "write",
    "gitlab_unprotect_branch": "write",
    "gitlab_unprotect_environment": "write",
    "gitlab_unprotect_tag": "write",
    "gitlab_update_environment": "write",
    "gitlab_update_epic": "write",
    "gitlab_update_issue": "write",
    "gitlab_update_label": "write",
    "gitlab_update_milestone": "write",
    "gitlab_update_note": "write",
    "gitlab_update_project_level_rule": "write",
    "gitlab_update_protected_environment": "write",
    "gitlab_update_release": "write",
    "gitlab_update_runner_details": "write",
    "gitlab_update_snippet": "write",
    "gitlab_update_user": "write",
    "gitlab_update_wiki_page": "write",
    "gitlab_upload_wiki_page_attachment": "write",
    "gitlab_verify_runner_authentication": "write",
}


def _api_methods() -> dict[str, object]:
    """The public api package methods in the effect-check's scan order."""
    api_pkg = importlib.import_module(f"{PACKAGE}.api")
    methods: dict[str, object] = {}
    for module_info in pkgutil.iter_modules(api_pkg.__path__):
        module = importlib.import_module(f"{PACKAGE}.api.{module_info.name}")
        for _, klass in inspect.getmembers(module, inspect.isclass):
            if klass.__module__ != module.__name__:
                continue
            for name, fn in vars(klass).items():
                if callable(fn) and not name.startswith("_"):
                    methods.setdefault(name, fn)
    return methods


@pytest.fixture(scope="module")
def server() -> tuple[dict[str, object], object]:
    """(The served tools by name, the server) from an offline build."""
    from scion_sdk.connector import build_server

    async def _build():
        _, mcp = build_server(
            PACKAGE, command_args=["--transport", "stdio", "--auth-type", "none"]
        )
        tools = {t.name: t for t in await mcp.list_tools()}
        return tools, mcp

    return asyncio.run(_build())


@pytest.fixture(scope="module")
def served(server) -> dict[str, object]:
    return server[0]


# spec: CONN-GITLAB-API-R010.1
def test_every_write_verb_method_carries_the_destructive_declaration():
    methods = _api_methods()
    undeclared = sorted(
        name
        for name, fn in methods.items()
        if operation_verb(fn) in _WRITE_VERBS and not is_declared_destructive(fn)
    )
    assert undeclared == []
    for name in EXPLICIT_WRITES:
        assert is_declared_destructive(methods[name]), name


# spec: CONN-GITLAB-API-R010
def test_the_served_surface_table_is_complete(served):
    # Both directions: every served tool is named by the table, and no
    # table entry names a tool that is not served.
    assert set(EFFECTS) == set(served)


# spec: CONN-GITLAB-API-R010.2
def test_every_served_tool_matches_its_declared_effect(served):
    for name in sorted(EFFECTS):
        annotations = served[name].annotations
        assert annotations is not None, name
        if EFFECTS[name] == "write":
            assert annotations.read_only_hint is False, name
            assert annotations.destructive_hint is True, name
        else:
            assert annotations.read_only_hint is True, name
            assert annotations.destructive_hint is False, name


# spec: CONN-GITLAB-API-R010.4
def test_the_hand_written_tools_carry_their_declared_effects(server, served):
    _, mcp = server
    components = registered_tools(mcp)
    for name in HAND_WRITTEN_WRITES:
        fn = getattr(components[name], "fn", None)
        assert fn is not None, name
        assert is_declared_destructive(fn), name
        assert served[name].annotations.destructive_hint is True, name
        assert served[name].annotations.read_only_hint is False, name
    for name in HAND_WRITTEN_READS:
        fn = getattr(components[name], "fn", None)
        assert fn is not None, name
        assert is_declared_destructive(fn) is False, name
        assert served[name].annotations.read_only_hint is True, name
        assert served[name].annotations.destructive_hint is False, name


# spec: CONN-GITLAB-API-R010.2
def test_a_tool_no_declaration_names_is_refused_at_serve_time(server):
    # The alignment fails closed: a tool no declaration names raises at
    # serve time instead of being served undeclared.
    _, mcp = server

    @mcp.tool()
    async def gitlab_undeclared_probe() -> str:
        """A tool no declaration names."""
        return "probe"

    with pytest.raises(ValueError, match="gitlab_undeclared_probe"):
        tool_effects.align_served_effects(mcp)


# spec: CONN-GITLAB-API-R016
@pytest.mark.spec("CONN-GITLAB-API-R016")
def test_every_contract_step_names_the_required_parameters() -> None:
    from scion_sdk.connector import build_server

    from gitlab_api.connector_contracts import CONTRACTS

    _, server = build_server(PACKAGE, command_args=[])
    listed = asyncio.run(server.list_tools(run_middleware=False))
    schemas = {tool.name: tool.parameters for tool in listed}
    steps = [step for contract in CONTRACTS for step in contract.steps]
    assert len(steps) > 200
    for step in steps:
        schema = schemas[step.tool]
        assert set(schema.get("required", ())) <= set(step.params), step.tool
        assert set(step.params) <= set(schema["properties"]), step.tool
