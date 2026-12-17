# GitLab

[Pages](https://knuckles-team.github.io/gitlab-api/) | [Canopy](https://knuckles-team.github.io/architecture/#repo=gitlab-api) | [Organization](https://knuckles-team.github.io/)

[![PyPI](https://img.shields.io/pypi/v/gitlab-api)](https://pypi.org/project/gitlab-api/) [![License](https://img.shields.io/pypi/l/gitlab-api)](LICENSE) [![CI](https://github.com/Knuckles-Team/gitlab-api/actions/workflows/connector.yml/badge.svg)](https://github.com/Knuckles-Team/gitlab-api/actions/workflows/connector.yml)

Work with GitLab projects, merge requests, issues, pipelines, runners, environments and releases, with merges and deletes refused until you confirm them.

## What you can ask

- Which merge requests are open in my group, and which of them have a failing pipeline?
- Show me the log of the last failed job of the main pipeline and retry that job.
- Create an issue titled 'Update the runbook' with the label docs and a milestone for next month.

## Use it through Arbora

```bash
arbora plugin install --harness <harness>
```

`<harness>` is one of `claude-code`, `opencode`, `codex`, `grok`. Then ask your harness to find the tools: `find(intent="GitLab tools")`. Arbora serves this connector as the fleet server `gitlab-api`.

If `find` does not list the tools, the connector is not enabled in your Arbora yet. Ask the operator of your Arbora to enable `gitlab-api`, or start it yourself as below.

Without Arbora, install the package and start the server yourself:

```bash
pip install gitlab-api
GITLAB_TOKEN=your-access-token gitlab-api --transport stdio
```

## Example

Lists the projects you can see on the GitLab server; nothing is changed.

```python
act(
    op="fleet.call",
    params={
        "server": "gitlab-api",
        "tool": "gitlab_get_projects",
        "arguments": {},
    },
)
```

## Tools by purpose

216 tools; 103 only read and change nothing. The last column names every tool that changes or removes data.

| Purpose | What you can do | Tools that change or remove data |
|---|---|---|
| Projects | List, read, create, edit, archive, share and delete projects, and read their members, contributors, statistics and dependencies. | `gitlab_archive_project`, `gitlab_create_project`, `gitlab_delete_project`, `gitlab_delete_shared_project_link`, `gitlab_edit_project`, `gitlab_share_project`, `gitlab_unarchive_project` |
| Groups and namespaces | List and edit groups, and read their subgroups, projects, members and namespaces. | `gitlab_edit_group` |
| Branches | List, create, delete and protect branches. | `gitlab_create_branch`, `gitlab_delete_branch`, `gitlab_delete_merged_branches`, `gitlab_protect_branch`, `gitlab_unprotect_branch` |
| Tags | List, create, delete and protect tags. | `gitlab_create_tag`, `gitlab_delete_tag`, `gitlab_protect_tag`, `gitlab_unprotect_tag` |
| Commits | Read commits, diffs, statuses and signatures, create, cherry-pick and revert commits, and post build status. | `gitlab_cherry_pick_commit`, `gitlab_create_commit`, `gitlab_create_commit_comment`, `gitlab_post_build_status_to_commit`, `gitlab_revert_commit` |
| Merge requests | List, create, update, approve, merge and close merge requests, and read and resolve their discussions. | `gitlab_accept_merge_request`, `gitlab_approve_merge_request`, `gitlab_cancel_merge_when_pipeline_succeeds`, `gitlab_close_merge_request`, `gitlab_create_merge_request`, `gitlab_create_merge_request_discussion_note`, `gitlab_graphql_ops_delete_merge_request`, `gitlab_graphql_ops_update_merge_request`, `gitlab_mark_merge_request_ready`, `gitlab_resolve_merge_request_discussion`, `gitlab_set_merge_request_auto_merge`, `gitlab_unapprove_merge_request` |
| Approval rules | Read and manage approval rules for projects, groups and merge requests, and require code owner approval. | `gitlab_create_project_level_rule`, `gitlab_delete_project_level_rule`, `gitlab_edit_group_level_rule`, `gitlab_edit_project_level_rule`, `gitlab_require_code_owner_approvals_single_branch`, `gitlab_update_project_level_rule` |
| Issues and notes | List, create, update and delete issues, and read and write notes on them. | `gitlab_create_issue`, `gitlab_create_note`, `gitlab_delete_issue`, `gitlab_delete_note`, `gitlab_update_issue`, `gitlab_update_note` |
| Labels and milestones | Create, read, update and delete labels and milestones. | `gitlab_create_label`, `gitlab_create_milestone`, `gitlab_delete_label`, `gitlab_delete_milestone`, `gitlab_update_label`, `gitlab_update_milestone` |
| Epics | Create, read, update and delete group epics. | `gitlab_create_epic`, `gitlab_delete_epic`, `gitlab_update_epic` |
| Pipelines and jobs | List, run, retry and cancel pipelines, and read, run, retry, cancel and erase jobs and read their logs. | `gitlab_cancel_project_job`, `gitlab_erase_project_job`, `gitlab_graphql_ops_cancel_pipeline`, `gitlab_graphql_ops_create_pipeline`, `gitlab_graphql_ops_retry_pipeline`, `gitlab_retry_project_job`, `gitlab_run_pipeline`, `gitlab_run_project_job` |
| Pipeline schedules | Create, edit, run and delete pipeline schedules and their variables. | `gitlab_create_pipeline_schedule`, `gitlab_create_pipeline_schedule_variable`, `gitlab_delete_pipeline_schedule`, `gitlab_delete_pipeline_schedule_variable`, `gitlab_edit_pipeline_schedule`, `gitlab_run_pipeline_schedule`, `gitlab_take_pipeline_schedule_ownership` |
| Runners | List, register, pause, update and delete runners, enable them for projects, and reset their tokens. | `gitlab_delete_project_runner`, `gitlab_delete_runner`, `gitlab_enable_project_runner`, `gitlab_pause_runner`, `gitlab_register_new_runner`, `gitlab_reset_gitlab_runner_token`, `gitlab_reset_group_runner_token`, `gitlab_reset_project_runner_token`, `gitlab_reset_token`, `gitlab_update_runner_details`, `gitlab_verify_runner_authentication` |
| Environments | Create, update, stop and delete environments, and protect them. | `gitlab_create_environment`, `gitlab_delete_environment`, `gitlab_delete_stopped_environments`, `gitlab_protect_environment`, `gitlab_stop_environment`, `gitlab_stop_stale_environments`, `gitlab_unprotect_environment`, `gitlab_update_environment`, `gitlab_update_protected_environment` |
| Releases and packages | List, create, update and delete releases and their assets and evidence, and publish or download repository packages. | `gitlab_create_release`, `gitlab_create_release_evidence`, `gitlab_delete_release`, `gitlab_publish_repository_package`, `gitlab_update_release` |
| Deploy tokens | Create, list and delete deploy tokens for projects and groups. | `gitlab_create_group_deploy_token`, `gitlab_create_project_deploy_token`, `gitlab_delete_group_deploy_token`, `gitlab_delete_project_deploy_token` |
| Wikis and snippets | Read, write and delete wiki pages and snippets. | `gitlab_create_snippet`, `gitlab_create_wiki_page`, `gitlab_delete_snippet`, `gitlab_delete_wiki_page`, `gitlab_update_snippet`, `gitlab_update_wiki_page`, `gitlab_upload_wiki_page_attachment` |
| Users | List, read, create, update and delete users. | `gitlab_create_user`, `gitlab_delete_user`, `gitlab_update_user` |
| Security | Read vulnerabilities of a project or group. | none |
| GraphQL and raw API | Run raw GraphQL queries, discover the GraphQL schema, or send any request to the GitLab REST API. | `gitlab_api_request`, `gitlab_graphql` |
| GitLab instances | List the configured GitLab servers by name, without tokens. | none |
| Webhooks | Verify a signed webhook delivery and turn it into a normalised event. | none |
| Knowledge graph | Load GitLab projects and pipeline runs into the knowledge graph. | `gitlab_ingest_pipelines`, `gitlab_ingest_projects` |

## Settings

| Setting | Required | What it does |
|---|---|---|
| `GITLAB_TOKEN` | yes | A GitLab personal, project or group access token with the scopes you need. |
| `GITLAB_URL` | no | Address of your GitLab server; defaults to gitlab.com. |
| `GITLAB_INSTANCES` | no | Names of several GitLab servers when you work with more than one. |
| `GITLAB_REQUEST_TIMEOUT` | no | Seconds to wait for a reply from GitLab. |

Transport, port, TLS profile and telemetry settings that every connector shares come from the SDK (`SCION_*` and `MCP_*`; see the scion-sdk documentation). Secrets are never written to logs.

## Development

```bash
scripts/bootstrap.sh
uv run pytest
```

Architecture and the full environment-variable reference are in [`docs/`](docs/).

## License

MIT. See [LICENSE](LICENSE).
