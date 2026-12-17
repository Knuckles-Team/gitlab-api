# CONN-GITLAB-API-CONNECTOR-CONTENT — The connector serves its packaged content

Part: conn.infra.gitlab-api — gitlab-api

Owner: gitlab-api. Cross-repo IDs: `SCION-CONNECTOR-CONTROL-R071`, `SCION-CONNECTOR-CONTROL-R073`.

## Purpose and user stories

The `gitlab-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

## Why a new spec

The specs of this repository were read; none owns this capability. This spec states it for this connector only.

## Scope and interfaces

In scope: the rows of [requirements.md](requirements.md). Out of scope: the SDK modules and the engine, which own the shared capabilities.

## User Scenarios & Testing

### User Story 1 - The connector serves its packaged content (Priority: P1)

The `gitlab-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

**Acceptance Scenarios**:

1. **Given** the connector is configured, **When** the behaviour of row `CONN-GITLAB-API-CONNECTOR-CONTENT-R001` (default content) is exercised, **Then** `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt.
2. **Given** the connector is configured, **When** the behaviour of row `CONN-GITLAB-API-CONNECTOR-CONTENT-R002` (ontology joins the parent graph) is exercised, **Then** the test parses each ontology and finds no orphan class beyond the pending list. Test: `tests/test_ontology_parent_link.py::test_ontology_joins_the_parent_graph`.
3. **Given** the connector is configured, **When** the behaviour of row `CONN-GITLAB-API-CONNECTOR-CONTENT-R004` (competency-question paths) is exercised, **Then** the test finds no shared-class declaration, the `state` domain on `Issue` and no null mapping. Test: `tests/test_cq_paths.py::test_shared_concepts_are_not_redeclared`.
4. **Given** the connector is configured, **When** the behaviour of row `CONN-GITLAB-API-CONNECTOR-CONTENT-R008` (pack extends only the core ontology) is exercised, **Then** no core class or property is redeclared and no retired IRI base remains. Test: `tests/test_pack_extends_core.py::test_pack_declares_no_core_term`.

### Edge Cases

- If `CONN-GITLAB-API-CONNECTOR-CONTENT-R001` is not met, its proving test fails: default content.
- If `CONN-GITLAB-API-CONNECTOR-CONTENT-R002` is not met, its proving test fails: ontology joins the parent graph.
- If `CONN-GITLAB-API-CONNECTOR-CONTENT-R004` is not met, its proving test fails: competency-question paths.
- If `CONN-GITLAB-API-CONNECTOR-CONTENT-R008` is not met, its proving test fails: pack extends only the core ontology.

## Requirements

- **FR-001**: Default content. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R001`.
- **FR-002**: Ontology joins the parent graph. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R002`.
- **FR-003**: Competency-question paths. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R004`.
- **FR-004**: Owner and assignee edges. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R005`.
- **FR-005**: Pack extends only the core ontology. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R008`.
- **FR-006**: GitLab operator agent. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R011`.
- **FR-007**: GitLab project administrator agent. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R012`.
- **FR-008**: GitLab release manager agent. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R013`.
- **FR-009**: GitLab triage lead agent: issues are triaged and linked to work, and vulnerabilities are resolved. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R014`.

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R001`.
- **SC-002**: The test parses each ontology and finds no orphan class beyond the pending list. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R002`.
- **SC-003**: The test finds no shared-class declaration, the `state` domain on `Issue` and no null mapping. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R004`.
- **SC-004**: `tests/test_catalog_edges.py::test_every_declared_edge_is_an_ontology_property_of_its_record_type` and `::test_project_and_issue_references_become_owner_and_assignee_edges`. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R005`.
- **SC-005**: No pack term redeclares a core term and no retired IRI base remains. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R008`.
- **SC-006**: The prompt `gitlab-mcp-operator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R011`.
- **SC-007**: The prompt `gitlab-mcp-project-administrator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R012`.
- **SC-008**: The prompt `gitlab-mcp-release-manager` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R013`.
- **SC-009**: The prompt `gitlab-mcp-triage-lead` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-GITLAB-API-CONNECTOR-CONTENT-R014`.

## Assumptions

- The external system is reachable with operator-supplied credentials.
- The SDK and engine contracts the rows cite are at the floors declared in `pyproject.toml`.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-GITLAB-API-CONNECTOR-CONTENT-R001` | [plan.md](plan.md) | T-001 | [test-spec.md](test-spec.md) |
| FR-002 | `CONN-GITLAB-API-CONNECTOR-CONTENT-R002` | [plan.md](plan.md) | T-002 | [test-spec.md](test-spec.md) |
| FR-003 | `CONN-GITLAB-API-CONNECTOR-CONTENT-R004` | [plan.md](plan.md) | T-003 | [test-spec.md](test-spec.md) |
| FR-004 | `CONN-GITLAB-API-CONNECTOR-CONTENT-R005` | [plan.md](plan.md) | T-004 | [test-spec.md](test-spec.md) |
| FR-005 | `CONN-GITLAB-API-CONNECTOR-CONTENT-R008` | [plan.md](plan.md) | T-007 | [test-spec.md](test-spec.md) |
| FR-006 | `CONN-GITLAB-API-CONNECTOR-CONTENT-R011` | [plan.md](plan.md) | T-008 | [test-spec.md](test-spec.md) |
| FR-007 | `CONN-GITLAB-API-CONNECTOR-CONTENT-R012` | [plan.md](plan.md) | T-009 | [test-spec.md](test-spec.md) |
| FR-008 | `CONN-GITLAB-API-CONNECTOR-CONTENT-R013` | [plan.md](plan.md) | T-010 | [test-spec.md](test-spec.md) |
| FR-009 | `CONN-GITLAB-API-CONNECTOR-CONTENT-R014` | [plan.md](plan.md) | T-011 | [test-spec.md](test-spec.md) |

## Cross-connector use cases

The gitlab-api connector's served record classes join with the classes other fleet connectors serve through the identities below. Each competency question joins a class this connector serves with a declared core class the fleet's queries read.

### CQ-1 Which served merge request records reference a branch through the targetsBranch link?

- Join keys: the served merge request identity and the branch it references through targetsBranch.
- OWL: core:MergeRequest :targetsBranch core:Branch.
- SHACL: every served merge request that follows targetsBranch resolves to a declared core:Branch.
- UQL: SELECT ?d ?c WHERE { ?d a core:MergeRequest ; gitlab:targetsBranch ?c . ?c a core:Branch }.

### CQ-2 Which served pipeline records reference a job through the hasJob link?

- Join keys: the served pipeline identity and the job it references through hasJob.
- OWL: swarm:Pipeline :hasJob core:Job.
- SHACL: every served pipeline that follows hasJob resolves to a declared core:Job.
- UQL: SELECT ?d ?c WHERE { ?d a swarm:Pipeline ; gitlab:hasJob ?c . ?c a core:Job }.

### CQ-3 Which served job records reference a runner through the ranOnRunner link?

- Join keys: the served job identity and the runner it references through ranOnRunner.
- OWL: core:Job :ranOnRunner core:Runner.
- SHACL: every served job that follows ranOnRunner resolves to a declared core:Runner.
- UQL: SELECT ?d ?c WHERE { ?d a core:Job ; gitlab:ranOnRunner ?c . ?c a core:Runner }.
