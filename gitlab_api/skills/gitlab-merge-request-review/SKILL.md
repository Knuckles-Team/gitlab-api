---
name: gitlab-merge-request-review
skill_type: skill
description: >-
  Review and merge GitLab merge requests via the gitlab-api MCP server — by default the MRs assigned to you or where you are a reviewer, optionally scoped to a project, group, or the whole instance. Use when the agent must review open MRs, verify CI, approve, merge, or set auto-merge.
license: MIT
tags: []
metadata:
  author: Knuckles-Team
  version: '1.0.0'
---
# Gitlab Merge Request Review

Scope: Review and merge GitLab merge requests via the gitlab-api MCP server — by default the MRs assigned to you or where you are a reviewer, optionally scoped to a project, group, or the whole instance. Read an MR, gate it on a green pipeline (pipeline → jobs → job log), then approve, accept/merge, or set merge-when-pipeline-succeeds (auto-merge) — writes are confirmed with the user and CI-gated. Use when the agent must review open MRs, verify CI, approve, merge, or set auto-merge. Do NOT use to open an MR (gitlab-merge-request-create), review issues (gitlab-issues), or review pipelines broadly (gitlab-pipelines).

Typed gitlab_* tools take project_id (id or URL-encoded path) explicitly; resolve it before acting.

## Rules

- Resolve project_id (and the merge request or issue iid) before any call.
- Read first, then change, then read the object back.
- Delete, erase and merge-class tools need an explicit request; ask first.

## Steps

1. List the requests to review with `gitlab_get_merge_requests`(assignee_id, state) or `gitlab_get_project_merge_requests`(project_id). Verify each row shows its iid and project.
2. Read one request with `gitlab_get_project_merge_request`(project_id) and its approvals with `gitlab_get_approval_state_merge_requests`. Verify the diff and approval state load.
3. Gate on CI with `gitlab_get_pipelines`(project_id, status). Verify the latest pipeline for the source branch is `success`.
4. Approve with `gitlab_approve_merge_request`(project_id) once reviewed. Verify the approval count in `gitlab_get_approval_state_merge_requests` increased.
5. Merge with `gitlab_accept_merge_request`(project_id) only on explicit request. Verify the merge request state reads `merged`.

## Failure recovery

| Failure | Cause | Recovery |
|---------|-------|----------|
| Pipeline not green | CI failed or still running | Read jobs with `gitlab_get_pipeline_jobs`(project_id, pipeline_id) and report the failure; do not merge |
| Merge refused | Missing approvals or conflicts | Read `gitlab_get_approval_state_merge_requests` and report what is missing |
| Wrong merge request | Iid or project mismatch | Re-read with `gitlab_get_project_merge_requests` and confirm the iid |

## Task workflows

### review-a-merge-request

Read a merge request, its approvals, commits and discussions. Contract steps, in order:

1. `gitlab_get_approval_state_merge_requests`(; optional project_id, merge_request_iid)
2. `gitlab_get_commit`(; optional project_id, commit_hash, stats)
3. `gitlab_get_commit_comments`(; optional project_id, commit_hash, max_pages, page, per_page)
4. `gitlab_get_commit_diff`(; optional project_id, commit_hash, max_pages, page, per_page)
5. `gitlab_get_commit_discussions`(; optional project_id, commit_hash, max_pages, page, per_page)
6. `gitlab_get_commit_gpg_signature`(; optional project_id, commit_hash)
7. `gitlab_get_commit_merge_requests`(; optional project_id, commit_hash, state, max_pages, page, per_page)
8. `gitlab_get_commit_references`(; optional project_id, commit_hash, max_pages, page, per_page)
9. `gitlab_get_commit_statuses`(; optional project_id, commit_hash, ref, name, pipeline_id, all, max_pages, page, per_page)
10. `gitlab_get_commits`(; optional project_id, path, since, until, all, with_stats, ref_name, max_pages, page, per_page)
11. `gitlab_get_group_merge_requests`(; optional group_id, max_pages, per_page, page)
12. `gitlab_get_merge_request_level_rules`(; optional project_id, merge_request_iid, page, per_page, max_pages)
13. `gitlab_get_merge_requests`(; optional approved_by_ids, approver_ids, assignee_id, author_id, author_username, created_after, created_before, deployed_after, deployed_before, environment, labels, milestone, my_reaction_emoji, order_by, reviewer_id, reviewer_username, scope, search, sort, source_branch, state, target_branch, updated_after, updated_before, view, with_labels_details, with_merge_status_recheck, wip, max_pages, per_page, page)
14. `gitlab_get_project_level_merge_request_rule`(; optional project_id, approval_rule_id)
15. `gitlab_get_project_level_merge_request_rules`(; optional project_id, page, per_page, max_pages)
16. `gitlab_get_project_merge_request`(; optional project_id, merge_request_iid)
17. `gitlab_get_project_merge_requests`(; optional approved_by_ids, approver_ids, assignee_id, author_id, author_username, created_after, created_before, deployed_after, deployed_before, environment, labels, milestone, my_reaction_emoji, project_id, order_by, reviewer_id, reviewer_username, scope, search, sort, source_branch, state, target_branch, updated_after, updated_before, view, with_labels_details, with_merge_status_recheck, wip, max_pages, per_page, page)
18. `gitlab_merge_request_level_approvals`(; optional project_id, merge_request_iid)

### deliver-a-merge-request

Read review feedback, reply to and resolve discussions, mark ready, arm or close a merge request and normalize webhook events. Contract steps, in order:

1. `gitlab_get_merge_request_discussions`(project_id, merge_request_iid; optional page, per_page)
2. `gitlab_resolve_merge_request_discussion`(project_id, merge_request_iid, discussion_id)
3. `gitlab_create_merge_request_discussion_note`(project_id, merge_request_iid, discussion_id, body)
4. `gitlab_get_merge_request_pipelines`(project_id, merge_request_iid; optional page, per_page)
5. `gitlab_set_merge_request_auto_merge`(project_id, merge_request_iid; optional sha)
6. `gitlab_close_merge_request`(project_id, merge_request_iid)
7. `gitlab_mark_merge_request_ready`(project_id, merge_request_iid)
8. `gitlab_normalize_scm_event`(headers, body)

### land-a-merge-request

Approve, merge or auto-merge a merge request and clean up branches. Contract steps, in order:

1. `gitlab_accept_merge_request`(; optional project_id, merge_request_iid)
2. `gitlab_approve_merge_request`(; optional project_id, merge_request_iid)
3. `gitlab_cancel_merge_when_pipeline_succeeds`(; optional project_id, merge_request_iid)
4. `gitlab_delete_branch`(; optional project_id, branch) (destructive: pass confirm=true only after the person agrees)
5. `gitlab_delete_merged_branches`(; optional project_id) (destructive: pass confirm=true only after the person agrees)
6. `gitlab_graphql_ops_delete_merge_request`(project_id, merge_request_iid; optional confirm) (destructive: pass confirm=true only after the person agrees)
7. `gitlab_graphql_ops_update_merge_request`(project_id, merge_request_iid; optional title, description, target_branch)
8. `gitlab_unapprove_merge_request`(; optional project_id, merge_request_iid)

### manage-approval-rules

Create, change and delete approval rules and code-owner approval. Contract steps, in order:

1. `gitlab_create_project_level_rule`(; optional project_id, approvals_required, name, applies_to_all_protected_branches, group_ids, protected_branch_ids, report_type, rule_type, user_ids, data)
2. `gitlab_delete_project_level_rule`(; optional project_id, approval_rule_id) (destructive: pass confirm=true only after the person agrees)
3. `gitlab_edit_group_level_rule`(; optional group_id, allow_author_approval, allow_committer_approval, allow_overrides_to_approver_list_per_merge_request, retain_approvals_on_push, require_reauthentication_to_approve, data)
4. `gitlab_edit_project_level_rule`(; optional project_id, allow_author_approval, allow_committer_approval, allow_overrides_to_approver_list_per_merge_request, retain_approvals_on_push, selective_code_owner_removals, require_reauthentication_to_approve, data)
5. `gitlab_get_group_level_rule`(; optional group_id)
6. `gitlab_get_project_level_rule`(; optional project_id)
7. `gitlab_require_code_owner_approvals_single_branch`(; optional project_id, branch)
8. `gitlab_update_project_level_rule`(; optional project_id, approval_rule_id, approvals_required, name, applies_to_all_protected_branches, group_ids, protected_branch_ids, user_ids, data)
