"""What GitLab provides to the core (SCION-CONNECTOR-CONTROL-R075.9).

Declared in typed code; the served ``connector://resources`` is derived from it.
"""

from __future__ import annotations

from scion_sdk.manifest.connector_declaration import (
    CapabilityClaim,
    ConnectorDeclaration,
    DashboardCard,
)

from scion_sdk.manifest.connector_profile import (
    ConnectorProfile,
    ProfileExample,
    ProfilePurpose,
    ProfileSetting,
)

PROFILE = ConnectorProfile(
    sentence=(
        "Work with GitLab projects, merge requests, issues, pipelines, runners, environments and releases, "
        "with merges and deletes refused until you confirm them."
    ),
    asks=(
        "Which merge requests are open in my group, and which of them have a failing pipeline?",
        "Show me the log of the last failed job of the main pipeline and retry that job.",
        "Create an issue titled 'Update the runbook' with the label docs and a milestone for next month.",
    ),
    example=ProfileExample(
        tool="gitlab_get_projects",
        arguments={},
        text="Lists the projects you can see on the GitLab server; nothing is changed.",
    ),
    purposes=(
        ProfilePurpose(
            purpose="Projects",
            can_do="List, read, create, edit, archive, share and delete projects, and read their members, contributors, statistics and dependencies.",
            tools=(
                "gitlab_get_project",
                "gitlab_get_projects",
                "gitlab_create_project",
                "gitlab_edit_project",
                "gitlab_delete_project",
                "gitlab_archive_project",
                "gitlab_unarchive_project",
                "gitlab_share_project",
                "gitlab_delete_shared_project_link",
                "gitlab_get_project_contributors",
                "gitlab_get_project_dependencies",
                "gitlab_get_project_groups",
                "gitlab_get_project_members",
                "gitlab_get_project_statistics",
            ),
        ),
        ProfilePurpose(
            purpose="Groups and namespaces",
            can_do="List and edit groups, and read their subgroups, projects, members and namespaces.",
            tools=(
                "gitlab_get_group",
                "gitlab_get_groups",
                "gitlab_edit_group",
                "gitlab_get_group_descendant_groups",
                "gitlab_get_group_members",
                "gitlab_get_group_projects",
                "gitlab_get_group_subgroups",
                "gitlab_get_nested_projects_by_group",
                "gitlab_get_namespace",
                "gitlab_get_namespaces",
            ),
        ),
        ProfilePurpose(
            purpose="Branches",
            can_do="List, create, delete and protect branches.",
            tools=(
                "gitlab_create_branch",
                "gitlab_delete_branch",
                "gitlab_delete_merged_branches",
                "gitlab_get_branch",
                "gitlab_get_branches",
                "gitlab_protect_branch",
                "gitlab_unprotect_branch",
                "gitlab_get_protected_branch",
                "gitlab_get_protected_branches",
            ),
        ),
        ProfilePurpose(
            purpose="Tags",
            can_do="List, create, delete and protect tags.",
            tools=(
                "gitlab_create_tag",
                "gitlab_delete_tag",
                "gitlab_get_tag",
                "gitlab_get_tags",
                "gitlab_protect_tag",
                "gitlab_unprotect_tag",
                "gitlab_get_protected_tag",
                "gitlab_get_protected_tags",
            ),
        ),
        ProfilePurpose(
            purpose="Commits",
            can_do="Read commits, diffs, statuses and signatures, create, cherry-pick and revert commits, and post build status.",
            tools=(
                "gitlab_get_commit*",
                "gitlab_create_commit*",
                "gitlab_cherry_pick_commit",
                "gitlab_revert_commit",
                "gitlab_post_build_status_to_commit",
            ),
        ),
        ProfilePurpose(
            purpose="Merge requests",
            can_do="List, create, update, approve, merge and close merge requests, and read and resolve their discussions.",
            tools=(
                "gitlab_accept_merge_request",
                "gitlab_approve_merge_request",
                "gitlab_unapprove_merge_request",
                "gitlab_cancel_merge_when_pipeline_succeeds",
                "gitlab_close_merge_request",
                "gitlab_create_merge_request",
                "gitlab_create_merge_request_discussion_note",
                "gitlab_get_group_merge_requests",
                "gitlab_get_merge_request_discussions",
                "gitlab_get_merge_request_pipelines",
                "gitlab_get_merge_requests",
                "gitlab_get_project_merge_request",
                "gitlab_get_project_merge_requests",
                "gitlab_mark_merge_request_ready",
                "gitlab_resolve_merge_request_discussion",
                "gitlab_set_merge_request_auto_merge",
                "gitlab_graphql_ops_update_merge_request",
                "gitlab_graphql_ops_delete_merge_request",
            ),
        ),
        ProfilePurpose(
            purpose="Approval rules",
            can_do="Read and manage approval rules for projects, groups and merge requests, and require code owner approval.",
            tools=(
                "gitlab_*_level_rule*",
                "gitlab_*_level_merge_request_rule*",
                "gitlab_merge_request_level_approvals",
                "gitlab_get_approval_state_merge_requests",
                "gitlab_require_code_owner_approvals_single_branch",
            ),
        ),
        ProfilePurpose(
            purpose="Issues and notes",
            can_do="List, create, update and delete issues, and read and write notes on them.",
            tools=(
                "gitlab_*_issue",
                "gitlab_*_issues",
                "gitlab_create_note",
                "gitlab_delete_note",
                "gitlab_get_note",
                "gitlab_get_notes",
                "gitlab_update_note",
            ),
        ),
        ProfilePurpose(
            purpose="Labels and milestones",
            can_do="Create, read, update and delete labels and milestones.",
            tools=("gitlab_*_label", "gitlab_*_labels", "gitlab_*_milestone", "gitlab_*_milestones"),
        ),
        ProfilePurpose(
            purpose="Epics",
            can_do="Create, read, update and delete group epics.",
            tools=("gitlab_*_epic", "gitlab_*_epics"),
        ),
        ProfilePurpose(
            purpose="Pipelines and jobs",
            can_do="List, run, retry and cancel pipelines, and read, run, retry, cancel and erase jobs and read their logs.",
            tools=(
                "gitlab_get_pipeline",
                "gitlab_get_pipelines",
                "gitlab_run_pipeline",
                "gitlab_get_pipeline_jobs",
                "gitlab_get_pipelines_triggered_from_schedule",
                "gitlab_graphql_ops_get_job",
                "gitlab_graphql_ops_create_pipeline",
                "gitlab_graphql_ops_retry_pipeline",
                "gitlab_graphql_ops_cancel_pipeline",
                "gitlab_*_project_job",
                "gitlab_get_project_jobs",
                "gitlab_get_project_job_log",
            ),
        ),
        ProfilePurpose(
            purpose="Pipeline schedules",
            can_do="Create, edit, run and delete pipeline schedules and their variables.",
            tools=("gitlab_*_pipeline_schedule*",),
        ),
        ProfilePurpose(
            purpose="Runners",
            can_do="List, register, pause, update and delete runners, enable them for projects, and reset their tokens.",
            tools=("gitlab_*_runner*", "gitlab_reset_token"),
        ),
        ProfilePurpose(
            purpose="Environments",
            can_do="Create, update, stop and delete environments, and protect them.",
            tools=("gitlab_*_environment*",),
        ),
        ProfilePurpose(
            purpose="Releases and packages",
            can_do="List, create, update and delete releases and their assets and evidence, and publish or download repository packages.",
            tools=("gitlab_*_release*", "gitlab_*_repository_package*"),
        ),
        ProfilePurpose(
            purpose="Deploy tokens",
            can_do="Create, list and delete deploy tokens for projects and groups.",
            tools=("gitlab_*_deploy_token*",),
        ),
        ProfilePurpose(
            purpose="Wikis and snippets",
            can_do="Read, write and delete wiki pages and snippets.",
            tools=("gitlab_*_wiki_*", "gitlab_*_snippet", "gitlab_*_snippets"),
        ),
        ProfilePurpose(
            purpose="Users",
            can_do="List, read, create, update and delete users.",
            tools=("gitlab_*_user", "gitlab_*_users"),
        ),
        ProfilePurpose(
            purpose="Security",
            can_do="Read vulnerabilities of a project or group.",
            tools=("gitlab_*_vulnerabilit*",),
        ),
        ProfilePurpose(
            purpose="GraphQL and raw API",
            can_do="Run raw GraphQL queries, discover the GraphQL schema, or send any request to the GitLab REST API.",
            tools=("gitlab_graphql", "gitlab_discover_graphql_schema", "gitlab_api_request"),
        ),
        ProfilePurpose(
            purpose="GitLab instances",
            can_do="List the configured GitLab servers by name, without tokens.",
            tools=("gitlab_instances_*",),
        ),
        ProfilePurpose(
            purpose="Webhooks",
            can_do="Verify a signed webhook delivery and turn it into a normalised event.",
            tools=("gitlab_normalize_scm_event",),
        ),
        ProfilePurpose(
            purpose="Knowledge graph",
            can_do="Load GitLab projects and pipeline runs into the knowledge graph.",
            tools=("gitlab_ingest_*",),
        ),
    ),
    settings=(
        ProfileSetting(
            name="GITLAB_TOKEN",
            required=True,
            meaning="A GitLab personal, project or group access token with the scopes you need.",
            example="your-access-token",
        ),
        ProfileSetting(
            name="GITLAB_URL",
            required=False,
            meaning="Address of your GitLab server; defaults to gitlab.com.",
            example="https://gitlab.example.com",
        ),
        ProfileSetting(
            name="GITLAB_INSTANCES",
            required=False,
            meaning="Names of several GitLab servers when you work with more than one.",
        ),
        ProfileSetting(
            name="GITLAB_REQUEST_TIMEOUT",
            required=False,
            meaning="Seconds to wait for a reply from GitLab.",
            example="30",
        ),
    ),
)

DECLARATION = ConnectorDeclaration(
    title="GitLab",
    capabilities=(
        CapabilityClaim(id="git", tool="gitlab_get_branch"),
        CapabilityClaim(id="ci", tool="gitlab_get_pipeline"),
    ),
    dashboard=DashboardCard(widget_type="gitlab", name="GitLab", category="DevOps", icon="gitlab", env_prefix="GITLAB"),
    profile=PROFILE,
)
