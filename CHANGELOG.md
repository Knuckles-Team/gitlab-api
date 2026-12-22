# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [27.5.0] - 2026-12-22

### Breaking
- A tool lists only the parameters that reach GitLab. About 4,300 entries without a documented effect on their tool's endpoint are gone, and a call that still passes one is refused. For example, `gitlab_get_projects` no longer takes `group_id`; `gitlab_get_group_projects` lists the projects of a group.
- `gitlab_get_group_vulnerabilities` is removed: GitLab documents no such endpoint. `gitlab_get_project_vulnerabilities` lists those of a project.

### Added
- The answer of a list that goes on holds `next_page`, the page to ask for next.
- `page`, `per_page` and `max_pages` on every list that had none.

### Fixed
- These filters reach GitLab: `scope` of jobs and merge requests; `order_by`, `sort` and `include_html_description` of releases; type, name, version and order of packages; `render_html` and `version` of a wiki page; `created_before` and `sort` of merge requests; `name` of environments; `visibility` of groups; and every filter set to `false`.
- Filters accept the values GitLab documents, for example `order_by="last_activity_at"` for projects.
- `scopes` of a new deploy token is sent as a list and may name several.

## [27.4.0] - 2026-12-22

### Breaking
- `gitlab_publish_repository_package` and `gitlab_upload_wiki_page_attachment` need `content`: text, or base64 with `encoding="base64"`. `branch` of the attachment is optional.
- `gitlab_get_project_deploy_token`, `gitlab_delete_project_deploy_token`, `gitlab_get_group_deploy_token` and `gitlab_delete_group_deploy_token` need `deploy_token_id`.
- `gitlab_download_release_asset` needs `project_id` in place of `group_id`.
- `name` of `gitlab_create_release` and `gitlab_update_release` is a text, not a list.
- `dry_run` exists only on `gitlab_cherry_pick_commit`, `gitlab_revert_commit` and `gitlab_delete_stopped_environments`, the endpoints for which GitLab documents it. Every other tool refuses the argument, and every tool refuses it inside a free body such as `data`.

### Changed
- `gitlab_instances_list` also answers `count`.
- `gitlab_delete_stopped_environments` always sends `dry_run`: the default `true` deletes nothing, `dry_run=false` schedules the deletion.
- A cherry-pick or revert dry run answers `committed: false` and says that nothing was committed. Cherry-pick and `gitlab_create_commit` send `message`.
- A list starts at `page`, returns each page once and in order, and fails when one of its pages fails. The lists of a commit are read page by page.

### Fixed
- The package holds only `gitlab_api`.
- These operations send their request and accept the answer: tags and protected tags, branch protection and code-owner approvals, job runs with variables, deploy tokens, labels, milestones, epics, snippets, notes, approval rules, members, runners, namespaces, wiki lists, commit references, discussions and signatures, pipeline-schedule ownership and release assets.
- Project paths, branches, tags and labels with a slash or a space are encoded. An empty name, `.` and `..` are refused.
- `gitlab_delete_branch` reports a deleted branch as deleted; GitLab answers without a body.
- A release carries its `name` and a wiki page its `format`.

## [27.3.26] - 2026-12-03

### Added
- Merge-request delivery tools: list discussions, resolve a discussion, reply to a discussion, list merge-request pipelines, set auto-merge for an expected head commit (owner approval required), close a merge request and mark a draft ready.
- Change-proposal, review-thread, check-run and review records, and a webhook event normalizer registered with the shared-token scheme.
- Review and ReviewThread ontology mappings; Job and MergeRequest map to PipelineJob and MergeRequest.
- Tests bind R004, R005, R006, R007 and the default-content row.

### Fixed
- `get_project_merge_request` accepts `merge_request_iid`.

## [27.3.25] - 2026-12-03

### Changed
- Require scion-sdk 0.14.1. The server starts under the SDK's served-security profile and its owner-approval check.

## [27.3.24] - 2026-12-03

### Changed
- Require scion-sdk 0.14. Every merge-style operation (`accept_merge_request`, `approve_merge_request`, `create_merge_request`, `unapprove_merge_request`) declares `owner_approval_required`, so the server starts under the SDK's approval-flag check.

## [27.3.23] - 2026-11-12

### Fixed
- Declare what the package imports directly: the SDK `requests` extra for the API client's HTTP layer and `pydantic[email]` for the email-typed models. The package no longer fails to import in an environment that relied on another package to supply them.

## [27.3.22] - 2026-11-07

### Changed
- A GraphQL failure now reaches the caller as a typed error: `Query execution failed: TransportQueryError (<category>)` with a closed category (`not_found`, `forbidden`, `invalid_input`, `conflict`, `server_error` or `unknown`) and no GitLab text. A merge request update whose mutation answers an `errors` list raises `invalid_input`.
- Require `scion-sdk[graphql,mcp]>=0.10.1`.

## [27.3.20] - 2026-11-06

### Changed
- Connector surface: agent-definition prompts (operator, release manager, project administrator, triage lead), task skills, tool-use contracts for all 208 tools, data locations and roles.
- Require `scion-sdk[graphql,mcp]>=0.9.0`; `uv.lock` relocked.
- The `Api` client methods now take explicit typed keyword parameters instead of `**kwargs`; `create_project` gains typed fields for the common body parameters.
- The condensed action-routed `gitlab_<domain>` modules and `api_request` are removed; the GraphQL operations, instance and ingestion tools are typed (`gitlab_graphql_ops_*`, `gitlab_instances_*`).

## [27.3.18] - 2026-11-05

### Fixed
- `MergeRequestModel.title` is optional, so the merge-request read tools no longer demand a title.
- `gitlab_graphql_ops` failures return the redacted exception message and the expected parameter names.
- REST and GraphQL requests time out after `GITLAB_REQUEST_TIMEOUT` seconds (default 30).

## [27.3.17] - 2026-10-30

### Changed
- Require `scion-sdk>=0.6.4,<0.7.0`; `uv.lock` relocked.

## [27.3.15] - 2026-10-27

### Added
- Add the packaged GitLab API development skill, Pages spec dashboard, and focused contract tests.

## [27.3.13] - 2026-10-24

### Added
- Owner and assignee edges on the ingest sources (SDK 0.5.5 `EdgeSpec`): project to owner and namespace group,
  issue to author and assignees, with the `Person` record type (CONN-GITLAB-API-CONNECTOR-CONTENT-R005).

## [27.3.12] - 2026-10-24

### Fixed
- Requires `agent-connector-sdk>=0.5.3`: extra registrations receive a `RegistrationContext`, so `register_prompts` takes the context and reads the server from it.

## [27.3.11] - 2026-10-24

### Changed
- Central connector migration: requires `agent-connector-sdk>=0.5.2`; server bootstrap, version, containers, ontology artifacts, security scaffold and pre-commit config are provided centrally.

## [Unreleased]

### Added
- Action-Routed pattern to `mcp_server.py` for advanced scalability.

### Changed
- Massively consolidated MCP tools (from 169 fragmented endpoints to 18 Action-Routed tools) to adhere to the IDE 100-tool hard cap and optimize LLM token consumption.
- Replaced `_` prefixed parameters with standardized `kwargs` driven arguments in `mcp_server.py`.
- Enforced `Field()` descriptions across all MCP endpoints for clarity.

### Fixed
- Fixed bug with legacy underscore-prefixed variables not mapping correctly in the validation pipelines.

## [25.15.56] - 2026-04-29

### Added
- Initial release
