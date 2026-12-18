# CONN-GITLAB-API — Test specification

Governing spec: [spec.md](spec.md).

| Requirement | Test | Observation |
|---|---|---|
| `CONN-GITLAB-API-R001` | `tests/test_ingest_sources.py::test_declares_ingestible_sources` | The declaration validates and its tools are the read operations `get_projects` and `get_issues`. |
| `CONN-GITLAB-API-R002` | `tests/test_fleet_name.py::test_connector_name_is_the_fleet_name` | Every connector name in the package is `gitlab-mcp`. |
| `CONN-GITLAB-API-R003` | `tests/test_gitlab_gql.py::test_wrapper_delegates_to_shared_graphql_client` | The wrapper uses the endpoint, bearer header, TLS profile and schema fetch of the shared client. |
| `CONN-GITLAB-API-R004` | `tests/test_merge_request_served.py::test_served_tools_and_normalizer_round_trip` | Merge-request delivery tools (rollup). |
| `CONN-GITLAB-API-R004.1` | `tests/test_merge_request_tools.py::test_get_merge_request_maps_to_change_proposal_ref` | Read one merge request as a change-proposal record. |
| `CONN-GITLAB-API-R004.2` | `tests/test_merge_request_tools.py::test_discussions_map_to_review_threads` | List the discussions of a merge request. |
| `CONN-GITLAB-API-R004.3` | `tests/test_merge_request_tools.py::test_resolve_discussion_is_idempotent` | Resolve one discussion. |
| `CONN-GITLAB-API-R004.4` | `tests/test_merge_request_tools.py::test_discussion_reply_bounds_the_body` | Reply to a discussion. |
| `CONN-GITLAB-API-R004.5` | `tests/test_merge_request_tools.py::test_merge_request_pipelines_map_to_check_runs` | List the pipelines of a merge request. |
| `CONN-GITLAB-API-R004.6` | `tests/test_merge_request_tools.py::test_pipeline_jobs_map_to_check_runs` | List the jobs of a pipeline. |
| `CONN-GITLAB-API-R004.7` | `tests/test_merge_request_tools.py::test_auto_merge_needs_approval_ref_and_matching_sha` | Set auto-merge for an expected head commit. |
| `CONN-GITLAB-API-R004.8` | `tests/test_merge_request_tools.py::test_cancel_auto_merge_needs_no_approval` | Cancel auto-merge. |
| `CONN-GITLAB-API-R004.9` | `tests/test_merge_request_tools.py::test_close_merge_request_is_destructive_and_idempotent` | Close a merge request without merging. |
| `CONN-GITLAB-API-R004.10` | `tests/test_merge_request_tools.py::test_mark_ready_is_idempotent` | Mark a draft merge request ready. |
| `CONN-GITLAB-API-R004.11` | `tests/test_merge_request_tools.py::test_approvals_map_to_review_records` | Read the approval state of a merge request. |
| `CONN-GITLAB-API-R004.12` | `tests/test_scm_events.py::test_each_event_maps_to_one_feedback_kind` | Normalize webhook events to feedback events. |
| `CONN-GITLAB-API-R004.13` | `tests/test_merge_request_tools.py::test_delivery_records_map_to_shared_classes` | Map delivery records to the shared ontology classes. |
| `CONN-GITLAB-API-R004.14` | `tests/test_merge_request_served.py::test_served_tools_and_normalizer_round_trip` | Hot-path proof: served merge-request tools. |
| `CONN-GITLAB-API-R005` | `tests/test_bug_002_005.py::test_no_tool_schema_requires_an_optional_field` | Optional input fields stay optional in served tool schemas. |
| `CONN-GITLAB-API-R006` | `tests/test_bug_002_005.py::test_graphql_failure_names_message_and_expected_kwargs` | GraphQL operation failures explain themselves. |
| `CONN-GITLAB-API-R006.1` | `tests/test_graphql_error_category.py::test_missing_merge_request_update_is_not_found_without_server_text` | Typed GraphQL tools return a typed failure category. |
| `CONN-GITLAB-API-R007` | `tests/test_bug_002_005.py::test_rest_session_applies_a_default_timeout` | Every GitLab request has a timeout. |

## Row test entries

- `CONN-GITLAB-API-R008`: `tests/test_scion_0_16.py::test_the_scion_sdk_0_16_line_is_served` — parses pyproject.toml, asserts every scion-sdk requirement holds >=0.16.0,<0.17, reads uv.lock for a resolved 0.16.x scion-sdk, and imports the SDK RefusalError the served refusals ride on.
- `CONN-GITLAB-API-R009`: `tests/test_person_lifecycle_served.py::test_the_four_lifecycle_tools_are_served_and_repeat_safely` (planned): the served listing holds the four tools, each marked as a write or read as its row says, and a repeat call changes nothing.
- `CONN-GITLAB-API-R009.1`: `tests/test_person_lifecycle.py::test_find_user_matches_exactly_and_refuses_ambiguity` (planned): an exact e-mail returns one user with its identities, a fragment returns `found: false`, and two accounts with the same e-mail refuse `USER_LOOKUP_AMBIGUOUS`.
- `CONN-GITLAB-API-R009.2`: `tests/test_person_lifecycle.py::test_ensure_federated_user_creates_linked_without_password_and_repeats` (planned): the recorded create request carries the identity link, `skip_confirmation` and `force_random_password` and no password; the second call reports `unchanged` and sends no write; a password argument refuses `PASSWORD_NOT_ALLOWED`.
- `CONN-GITLAB-API-R009.3`: `tests/test_person_lifecycle.py::test_set_user_state_is_idempotent_and_never_blocks_an_administrator` (planned): blocking a blocked user sends no write and reports `unchanged`; blocking an administrator refuses `ADMIN_STATE_REFUSED`; the result names the previous state.
- `CONN-GITLAB-API-R009.4`: `tests/test_person_lifecycle.py::test_set_member_is_idempotent_and_refuses_management_levels` (planned): adding at `reporter` twice sends one write; `owner` refuses `ACCESS_LEVEL_NOT_ALLOWED`; `none` removes and a second `none` reports `unchanged`.

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-GITLAB-API-R008` | n/a: the row reads a manifest and a lock, it takes no input | n/a: the dependency set is fixed by pyproject.toml | n/a: resolution is single-threaded at build time | n/a: the manifest and the lock resolve whole or not at all | n/a: reading them is a pure read | n/a: no I/O beyond the local files | n/a: the row holds no credential | `CONN-GITLAB-API-R008` (the bound test fails when a pin leaves the 0.16 line or the lock resolves another line) |
| `CONN-GITLAB-API-R009` | see the children | see the children | see the children | see the children | `CONN-GITLAB-API-R009` (every tool reports unchanged on a repeat) | see the children | see the children | `CONN-GITLAB-API-R009` (the tools are additive; the raw user tools stay) |
| `CONN-GITLAB-API-R009.1` | `CONN-GITLAB-API-R009.1` (no key or two keys refuse INVALID_INPUT) | `CONN-GITLAB-API-R009.1` (the GitLab users endpoint unreachable returns the SDK upstream refusal, no partial result) | n/a: a pure read | n/a: a single read | n/a: a read is repeat-safe | `CONN-GITLAB-API-R009.1` (the lookup asks for one page of two users at most) | `CONN-GITLAB-API-R009.1` (the caller's token must be allowed to list users; otherwise the SDK forbidden refusal) | n/a: additive read tool |
| `CONN-GITLAB-API-R009.2` | `CONN-GITLAB-API-R009.2` (a password or administrator argument refuses before any request) | `CONN-GITLAB-API-R009.1` (the lookup runs first; without it the tool refuses) | `CONN-GITLAB-API-R009.2` (a create that loses a race to the same username re-reads and reports `unchanged` or `linked`) | `CONN-GITLAB-API-R009.2` (a created user whose link write fails is reported `created` with `link: failed` and the next call completes the link) | `CONN-GITLAB-API-R009.2` (find first, then create; a repeat reports `unchanged`) | `CONN-GITLAB-API-R009.2` (each request has the connector timeout of `CONN-GITLAB-API-R007`) | `CONN-GITLAB-API-R009.2` (the caller needs an administrator token; a non-administrator token gets the SDK forbidden refusal) | `CONN-GITLAB-API-R009.2` (the rollback is `CONN-GITLAB-API-R009.3` to block, then the existing delete tool with its approval) |
| `CONN-GITLAB-API-R009.3` | `CONN-GITLAB-API-R009.3` (an unknown state refuses INVALID_INPUT) | `CONN-GITLAB-API-R009.3` (the current-state read must succeed before a write) | `CONN-GITLAB-API-R009.3` (the state is read and written in one call; a concurrent change shows in the reported previous state) | n/a: a single GitLab call | `CONN-GITLAB-API-R009.3` (a repeat reports `unchanged`) | `CONN-GITLAB-API-R009.3` (the connector timeout applies) | `CONN-GITLAB-API-R009.3` (an administrator or the caller's own account is refused) | `CONN-GITLAB-API-R009.3` (`active` is the inverse of `blocked`) |
| `CONN-GITLAB-API-R009.4` | `CONN-GITLAB-API-R009.4` (an unknown or management level refuses before any request) | `CONN-GITLAB-API-R009.4` (the group or project must exist; otherwise MEMBER_SCOPE_NOT_FOUND) | `CONN-GITLAB-API-R009.4` (add that finds the member present falls back to a change) | n/a: a single GitLab call | `CONN-GITLAB-API-R009.4` (a repeat reports `unchanged`) | `CONN-GITLAB-API-R009.4` (the connector timeout applies) | `CONN-GITLAB-API-R009.4` (the caller needs rights on the scope; otherwise the SDK forbidden refusal) | `CONN-GITLAB-API-R009.4` (the inverse is `none`) |
