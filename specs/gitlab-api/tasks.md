# CONN-GITLAB-API — Implementation tasks

Governing spec: [spec.md](spec.md). Design: [plan.md](plan.md). Rows: [requirements.md](requirements.md).

Each task line reads `- [ ] T001 [P] [US1] <ID>-R012.4 description`. Order is producer first.

- [x] T001 [US1] CONN-GITLAB-API-R001 Declare the `projects` and `issues` sources.
- [x] T002 [US1] CONN-GITLAB-API-R002 Fleet name.
- [x] T003 [US1] CONN-GITLAB-API-R003 Shared GraphQL client.
- [ ] T004 [US1] CONN-GITLAB-API-R004 Merge-request delivery tools (rollup).
- [ ] T005 [US1] CONN-GITLAB-API-R004.1 Read one merge request as a change-proposal record.
- [ ] T006 [US1] CONN-GITLAB-API-R004.2 List the discussions of a merge request.
- [ ] T007 [US1] CONN-GITLAB-API-R004.3 Resolve one discussion.
- [ ] T008 [US1] CONN-GITLAB-API-R004.4 Reply to a discussion.
- [ ] T009 [US1] CONN-GITLAB-API-R004.5 List the pipelines of a merge request.
- [ ] T010 [US1] CONN-GITLAB-API-R004.6 List the jobs of a pipeline.
- [ ] T011 [US1] CONN-GITLAB-API-R004.7 Set auto-merge for an expected head commit.
- [ ] T012 [US1] CONN-GITLAB-API-R004.8 Cancel auto-merge.
- [ ] T013 [US1] CONN-GITLAB-API-R004.9 Close a merge request without merging.
- [ ] T014 [US1] CONN-GITLAB-API-R004.10 Mark a draft merge request ready.
- [ ] T015 [US1] CONN-GITLAB-API-R004.11 Read the approval state of a merge request.
- [ ] T016 [US1] CONN-GITLAB-API-R004.12 Normalize webhook events to feedback events.
- [ ] T017 [US1] CONN-GITLAB-API-R004.13 Map delivery records to the shared ontology classes.
- [ ] T018 [US1] CONN-GITLAB-API-R004.14 Hot-path proof: served merge-request tools.
- [ ] T019 [US1] CONN-GITLAB-API-R005 Optional input fields stay optional in served tool schemas.
- [ ] T020 [US1] CONN-GITLAB-API-R006 GraphQL operation failures explain themselves.
- [ ] T021 [US1] CONN-GITLAB-API-R007 Every GitLab request has a timeout.
- [x] T022 [US1] CONN-GITLAB-API-R006.1 Typed GraphQL tools return a typed failure category.
- [x] T023 [US1] CONN-GITLAB-API-R008 Serve the scion-sdk 0.16 line: move the pin, relock, and bind the test.
- [x] T024 [US1] CONN-GITLAB-API-R009 Serve the four person-lifecycle tools as a rollup and bind the hot-path test.
- [x] T025 [US1] CONN-GITLAB-API-R009.1 Serve `gitlab_find_user`: exact lookup by e-mail, username or identity link, typed ambiguity refusal.
- [x] T026 [US1] CONN-GITLAB-API-R009.2 Serve `gitlab_ensure_federated_user`: password-less linked create, idempotent, never administrator.
- [x] T027 [US1] CONN-GITLAB-API-R009.3 Serve `gitlab_set_user_state`: block, unblock, deactivate, activate; idempotent; administrator guard.
- [x] T028 [US1] CONN-GITLAB-API-R009.4 Serve `gitlab_set_member`: bounded access levels, idempotent add, change and remove.
- [x] T029 [US1] CONN-GITLAB-API-R009.1.1 Serve the exact username lookup: send GitLab's `username=` parameter, never a fuzzy `search`.
- [x] T030 [US1] CONN-GITLAB-API-R009.1.2 Page every e-mail `search` to the end with `per_page=100` and the upstream pagination headers.
- [x] T031 [US1] CONN-GITLAB-API-R009.1.3 Refuse `USER_LOOKUP_TOO_BROAD` when a lookup outgrows the hard cap, never truncating.
- [x] T032 [US1] CONN-GITLAB-API-R009.1.4 Page the identity-link lookup like every other lookup, no page-size shortcut.
- [ ] T033 [US1] CONN-GITLAB-API-R010.1 Declare every write destructive through the one import-time mechanism.
- [ ] T034 [US1] CONN-GITLAB-API-R010.2 Enumerate the served surface and align every served annotation to its declaration.
- [ ] T035 [US1] CONN-GITLAB-API-R010.3 Serve the two instance configuration reads as closed named models.
- [ ] T036 [US1] CONN-GITLAB-API-R010.4 Declare the hand-written tools' effects and serve their annotations.
- [x] T037 [US2] CONN-GITLAB-API-R011 Offer a dry run only where GitLab documents one, and always send it.
- [x] T038 [US2] CONN-GITLAB-API-R012 Send the message of a created commit.
- [x] T039 [US2] CONN-GITLAB-API-R013 Make every operation send its request and return whole lists.
- [x] T040 [US2] CONN-GITLAB-API-R014 Use the documented addresses and names, and encode path values once.
- [x] T041 [US2] CONN-GITLAB-API-R015 Send the content of an uploaded package file or attachment.
- [ ] T042 [US2] CONN-GITLAB-API-R016 Offer only the parameters a tool sends; bound test `tests/test_every_operation.py::test_a_tool_lists_only_what_it_sends` (planned).
