---
name: gitlab-api-operations
skill_type: skill
description: >-
  Operate gitlab-api through governed MCP and Arbora capabilities for projects, groups, environments, runners, protection, releases, deploy tokens, wikis, snippets, users, and KG ingestion. Use for GitLab read, change, and ingestion work. Do NOT use for issues, merge requests, pipelines, or vulnerabilities (the domain skills).
license: MIT
tags: []
metadata:
  author: Knuckles-Team
  version: '1.0.0'
---
# Gitlab Api Operations

Typed gitlab_* tools take project_id (id or URL-encoded path) explicitly; resolve it before acting.

## Rules

- Resolve project_id (and the merge request or issue iid) before any call.
- Read first, then change, then read the object back.
- Delete, erase and merge-class tools need an explicit request; ask first.

## Steps

1. Resolve the target with `gitlab_get_project`(project_id) or `gitlab_get_projects`. Verify the returned id or path matches the project requested.
2. Select the task workflow below that matches the request, for example `gitlab_get_environments` for environments or `gitlab_get_runners` for runners. Verify the tool named exists in that workflow.
3. Read the current state first, for example `gitlab_get_environments`(project_id) or `gitlab_get_runners`. Verify the object exists before changing it.
4. Make the change with the workflow's tool, passing `confirm=true` only for destructive tools after the person agrees. Verify the response reports success and not an error.
5. Read the object back with the matching `gitlab_get_*` tool. Verify the changed field shows the new value.

## Failure recovery

| Failure | Cause | Recovery |
|---------|-------|----------|
| 404 or project not found | `project_id` is wrong or not URL-encoded | Call `gitlab_get_projects` with a search term and reuse the returned id or path |
| Destructive tool refused | `confirm=true` not given | Ask the person to approve, then call again with `confirm=true` |
| 403 forbidden | Token lacks the scope or role | Report the missing scope and ask for a token with it; do not change `GITLAB_TOKEN` yourself |

## Task workflows

### find-projects-and-groups

Find projects and groups and read their details, members and statistics. Contract steps, in order:

1. `gitlab_api_request`(method, endpoint; optional data, json)
2. `gitlab_discover_graphql_schema`(; optional type_name)
3. `gitlab_get_group`(; optional group_id)
4. `gitlab_get_group_descendant_groups`(; optional group_id, max_pages, per_page, page)
5. `gitlab_get_group_members`(; optional group_id, per_page, page, max_pages)
6. `gitlab_get_group_projects`(; optional group_id, visibility, max_pages, per_page, page)
7. `gitlab_get_group_subgroups`(; optional group_id, max_pages, per_page, page)
8. `gitlab_get_groups`(; optional visibility, max_pages, per_page, page)
9. `gitlab_get_namespace`(; optional namespace_id)
10. `gitlab_get_namespaces`(; optional search, owned_only, top_level_only, max_pages, page, per_page)
11. `gitlab_get_nested_projects_by_group`(; optional group_id, max_pages, page, per_page, order_by, visibility, archived, id_after, id_before, search, sort, min_access_level, owned, simple, starred, topic, active)
12. `gitlab_get_project`(; optional project_id)
13. `gitlab_get_project_contributors`(; optional project_id, max_pages, page, per_page, order_by, sort, ref)
14. `gitlab_get_project_dependencies`(; optional project_id, package_manager, max_pages, per_page, page)
15. `gitlab_get_project_groups`(; optional project_id, max_pages, page, per_page, search)
16. `gitlab_get_project_members`(; optional project_id, per_page, page, max_pages)
17. `gitlab_get_project_statistics`(; optional project_id)
18. `gitlab_get_projects`(; optional max_pages, page, per_page, order_by, repository_storage, visibility, archived, id_after, id_before, imported, include_hidden, include_pending_delete, membership, search, sort, min_access_level, owned, statistics, simple, starred, topic, topic_id, repository_checksum_failed, search_namespaces, active)
19. `gitlab_graphql`(query; optional variables, operation_name)
20. `gitlab_instances_get`(name)
21. `gitlab_instances_list`(no arguments)

### provision-a-project

Create or change a project or group and share it. Contract steps, in order:

1. `gitlab_archive_project`(; optional project_id)
2. `gitlab_create_project`()
3. `gitlab_delete_shared_project_link`(; optional project_id, group_id) (destructive: pass confirm=true only after the person agrees)
4. `gitlab_edit_group`(; optional group_id, name, path, auto_devops_enabled, avatar, default_branch, default_branch_protection, default_branch_protection_defaults, description, enabled_git_access_protocol, emails_enabled, lfs_enabled, mentions_disabled, prevent_sharing_groups_outside_hierarchy, project_creation_level, request_access_enabled, require_two_factor_authentication, shared_runners_setting, share_with_group_lock, subgroup_creation_level, two_factor_grace_period, visibility, extra_shared_runners_minutes_limit, file_template_project_id, membership_lock, prevent_forking_outside_group, shared_runners_minutes_limit, unique_project_download_limit, unique_project_download_limit_interval_in_seconds, unique_project_download_limit_allowlist, unique_project_download_limit_alertlist, auto_ban_user_on_excessive_projects_download, ip_restriction_ranges, allowed_email_domains_list, wiki_access_level, math_rendering_limits_enabled, lock_math_rendering_limits_enabled, duo_features_enabled, lock_duo_features_enabled, data)
5. `gitlab_edit_project`(; optional project_id, allow_merge_on_skipped_pipeline, only_allow_merge_if_all_status_checks_passed, approvals_before_merge, auto_devops_enabled, autoclose_referenced_issues, avatar, build_git_strategy, build_timeout, ci_config_path, ci_default_git_depth, ci_forward_deployment_enabled, ci_allow_fork_pipelines_to_run_in_parent_project, ci_separated_caches, container_expiration_policy_attributes, container_registry_access_level, default_branch, description, emails_disabled, enforce_auth_checks_on_uploads, external_authorization_classification_label, import_url, issues_template, keep_latest_artifact, lfs_enabled, merge_commit_template, merge_method, merge_pipelines_enabled, merge_requests_template, merge_trains_enabled, mirror_overwrites_diverged_branches, mirror_trigger_builds, mirror_user_id, mirror, mr_default_target_self, name, only_allow_merge_if_all_discussions_are_resolved, only_allow_merge_if_pipeline_succeeds, only_mirror_protected_branches, packages_enabled, path, printing_merge_request_link_enabled, public_builds, remove_source_branch_after_merge, repository_storage, request_access_enabled, resolve_outdated_diff_discussions, restrict_user_defined_variables, service_desk_enabled, shared_runners_enabled, squash_commit_template, squash_option, suggestion_commit_message, tag_list, topics, visibility, data)
6. `gitlab_share_project`(; optional project_id, group_id, expires_at, group_access, data)
7. `gitlab_unarchive_project`(; optional project_id)

### manage-environments

Create, protect, stop and delete environments. Contract steps, in order:

1. `gitlab_create_environment`(; optional project_id, description, name, cluster_agent_id, external_url, tier, kubernetes_namespace, flux_resource_path, auto_stop_setting, data)
2. `gitlab_delete_environment`(; optional project_id, environment_id) (destructive: pass confirm=true only after the person agrees)
3. `gitlab_delete_stopped_environments`(; optional project_id, before, limit, dry_run) (destructive: pass confirm=true only after the person agrees)
4. `gitlab_get_environment`(; optional project_id, environment_id)
5. `gitlab_get_environments`(; optional project_id, max_pages, page, per_page, name, search, states)
6. `gitlab_get_protected_environment`(; optional project_id, name)
7. `gitlab_get_protected_environments`(; optional project_id, max_pages, page, per_page)
8. `gitlab_protect_environment`(; optional project_id, name, deploy_access_levels, approval_rules, data)
9. `gitlab_stop_environment`(; optional project_id, environment_id, force)
10. `gitlab_stop_stale_environments`(; optional project_id, before)
11. `gitlab_unprotect_environment`(; optional project_id, name) (destructive: pass confirm=true only after the person agrees)
12. `gitlab_update_environment`(; optional project_id, description, environment_id, cluster_agent_id, external_url, tier, kubernetes_namespace, flux_resource_path, auto_stop_setting, data)
13. `gitlab_update_protected_environment`(; optional project_id, name, deploy_access_levels, approval_rules, data)

### manage-runners

Register, enable, pause, reset and delete runners. Contract steps, in order:

1. `gitlab_delete_project_runner`(; optional runner_id, project_id) (destructive: pass confirm=true only after the person agrees)
2. `gitlab_delete_runner`(; optional runner_id, token, data) (destructive: pass confirm=true only after the person agrees)
3. `gitlab_enable_project_runner`(; optional runner_id, project_id, data)
4. `gitlab_get_group_runners`(; optional paused, tag_list, group_id, status, max_pages, page, per_page)
5. `gitlab_get_project_runners`(; optional paused, tag_list, project_id, status, max_pages, page, per_page)
6. `gitlab_get_runner`(; optional runner_id)
7. `gitlab_get_runner_jobs`(; optional runner_id, status, max_pages, page, per_page)
8. `gitlab_get_runners`(; optional paused, tag_list, status, max_pages, page, per_page)
9. `gitlab_pause_runner`(; optional runner_id, description, active, paused, tag_list, run_untagged, locked, access_level, maintenance_note, maximum_timeout, data)
10. `gitlab_register_new_runner`(; optional description, active, paused, tag_list, run_untagged, locked, access_level, maintenance_note, info, token, maximum_timeout, data)
11. `gitlab_reset_gitlab_runner_token`(no arguments)
12. `gitlab_reset_group_runner_token`(; optional group_id)
13. `gitlab_reset_project_runner_token`(; optional project_id)
14. `gitlab_reset_token`(; optional runner_id, token, data)
15. `gitlab_update_runner_details`(; optional runner_id, description, active, paused, tag_list, run_untagged, locked, access_level, maintenance_note, maximum_timeout, data)
16. `gitlab_verify_runner_authentication`(; optional info, token, data)

### manage-protection

Protect and unprotect branches and tags. Contract steps, in order:

1. `gitlab_create_tag`(; optional project_id, tag, ref, message)
2. `gitlab_delete_tag`(; optional project_id, tag) (destructive: pass confirm=true only after the person agrees)
3. `gitlab_get_protected_branch`(; optional project_id, branch)
4. `gitlab_get_protected_branches`(; optional project_id, max_pages, page, per_page)
5. `gitlab_get_protected_tag`(; optional project_id, tag)
6. `gitlab_get_protected_tags`(; optional project_id, max_pages, page, per_page)
7. `gitlab_get_tag`(; optional project_id, tag)
8. `gitlab_get_tags`(; optional project_id, max_pages, page, per_page)
9. `gitlab_protect_branch`(; optional project_id, branch)
10. `gitlab_protect_tag`(; optional project_id, tag)
11. `gitlab_unprotect_branch`(; optional project_id, branch) (destructive: pass confirm=true only after the person agrees)
12. `gitlab_unprotect_tag`(; optional project_id, tag) (destructive: pass confirm=true only after the person agrees)

### publish-a-release

Create, read, change and delete releases and their assets and packages. Contract steps, in order:

1. `gitlab_create_release`(; optional project_id, tag_name, description, tag_message, ref, name, milestones, released_at, data)
2. `gitlab_create_release_evidence`(; optional project_id, tag_name)
3. `gitlab_delete_release`(; optional project_id, tag_name) (destructive: pass confirm=true only after the person agrees)
4. `gitlab_download_release_asset`(; optional project_id, tag_name, direct_asset_path)
5. `gitlab_download_repository_package`(; optional project_id, package_name, package_version, file_name)
6. `gitlab_get_group_releases`(; optional group_id, sort, simple, max_pages, page, per_page)
7. `gitlab_get_latest_release`(; optional project_id)
8. `gitlab_get_latest_release_asset`(; optional project_id, direct_asset_path)
9. `gitlab_get_latest_release_evidence`(; optional project_id)
10. `gitlab_get_release_by_tag`(; optional project_id, include_html_description, tag_name)
11. `gitlab_get_releases`(; optional project_id, order_by, sort, include_html_description, max_pages, page, per_page)
12. `gitlab_get_repository_packages`(; optional project_id, package_type, package_name, package_version, include_versionless, status, sort, max_pages, page, per_page)
13. `gitlab_publish_repository_package`(; optional project_id, package_name, package_version, file_name, content, encoding, select)
14. `gitlab_update_release`(; optional project_id, tag_name, description, name, milestones, released_at, data)

### manage-deploy-tokens

Create, read and delete deploy tokens. Contract steps, in order:

1. `gitlab_create_group_deploy_token`(; optional group_id, name, expires_at, username, scopes)
2. `gitlab_create_project_deploy_token`(; optional project_id, name, expires_at, username, scopes)
3. `gitlab_delete_group_deploy_token`(; optional group_id, deploy_token_id) (destructive: pass confirm=true only after the person agrees)
4. `gitlab_delete_project_deploy_token`(; optional project_id, deploy_token_id) (destructive: pass confirm=true only after the person agrees)
5. `gitlab_get_deploy_tokens`(; optional max_pages, page, per_page)
6. `gitlab_get_group_deploy_token`(; optional group_id, deploy_token_id)
7. `gitlab_get_group_deploy_tokens`(; optional group_id, max_pages, page, per_page)
8. `gitlab_get_project_deploy_token`(; optional project_id, deploy_token_id)
9. `gitlab_get_project_deploy_tokens`(; optional project_id, max_pages, page, per_page)

### manage-wikis-and-snippets

Read and edit wiki pages and snippets. Contract steps, in order:

1. `gitlab_create_snippet`(; optional project_id, title, file_name, content, visibility, data)
2. `gitlab_create_wiki_page`(; optional project_id, content, title, format_type, data)
3. `gitlab_delete_snippet`(; optional project_id, snippet_id) (destructive: pass confirm=true only after the person agrees)
4. `gitlab_delete_wiki_page`(; optional project_id, slug) (destructive: pass confirm=true only after the person agrees)
5. `gitlab_get_snippet`(; optional project_id, snippet_id)
6. `gitlab_get_snippets`(; optional project_id, page, per_page, max_pages)
7. `gitlab_get_wiki_list`(; optional project_id, with_content, page, per_page, max_pages)
8. `gitlab_get_wiki_page`(; optional project_id, slug, render_html, version)
9. `gitlab_update_snippet`(; optional project_id, snippet_id, title, file_name, content, visibility, data)
10. `gitlab_update_wiki_page`(; optional project_id, slug, content, title, format_type, data)
11. `gitlab_upload_wiki_page_attachment`(; optional project_id, content, file, encoding, branch)

### administer-users

Create, change and delete users. Contract steps, in order:

1. `gitlab_create_user`(; optional username, external, extern_uid, provider, email, password, name, admin, data)
2. `gitlab_delete_user`(; optional user_id) (destructive: pass confirm=true only after the person agrees)
3. `gitlab_get_user`(; optional user_id)
4. `gitlab_get_users`(; optional username, active, blocked, external, humans, exclude_internal, exclude_external, without_project_bots, extern_uid, provider, created_before, created_after, sort, order_by, two_factor, without_projects, admins, max_pages, page, per_page)
5. `gitlab_update_user`(; optional username, external, extern_uid, provider, user_id, email, password, name, admin, data)
6. `gitlab_find_user`(; optional email, username, provider, extern_uid) (read-only: exact match, never a fragment)
7. `gitlab_ensure_federated_user`(; optional username, email, name, provider, extern_uid, external, can_create_group, projects_limit, link_existing) (write: approval_ref required; never accepts a password)
8. `gitlab_set_user_state`(; optional user_id, state) (write: approval_ref required; never blocks an administrator)
9. `gitlab_set_member`(; optional scope, scope_id, user_id, access_level, expires_at) (write: approval_ref required; never grants maintainer or owner)

### ingest-projects

Mirror projects into the knowledge graph. Contract steps, in order:

1. `gitlab_get_projects`(; optional max_pages, page, per_page, order_by, repository_storage, visibility, archived, id_after, id_before, imported, include_hidden, include_pending_delete, membership, search, sort, min_access_level, owned, statistics, simple, starred, topic, topic_id, repository_checksum_failed, search_namespaces, active)
2. `gitlab_ingest_projects`(; optional membership, owned, search, per_page, max_pages)

### retire-a-project

Delete a project. Contract steps, in order:

1. `gitlab_delete_project`(; optional project_id) (destructive: pass confirm=true only after the person agrees)
