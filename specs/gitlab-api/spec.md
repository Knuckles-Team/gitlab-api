# CONN-GITLAB-API — GitLab ingestible sources and merge-request delivery

Owner: gitlab-api. Cross-repo IDs: SCION-SOURCE-INGEST-R004.19, SCION-SOURCE-INGEST-R004.21, ARBORA-OPS-R020.6.
Component: Connector
Part: conn.infra.gitlab-api — gitlab-api

An operator syncs GitLab records into the knowledge graph. The connector declares which records it can ingest and which read-only tool pages them. It also serves one tool per GitLab API operation that autonomous delivery of a change proposal needs.

## User Scenarios & Testing

### User Story 1 - Ingestible sources (Priority: P1)

An operator syncs GitLab projects and issues into the knowledge graph through declared read-only tools.

**Acceptance Scenarios**:

1. **Given** the packaged declaration, **When** the SDK loads it, **Then** each source names a mapped record type and a read-only operation tool.

### User Story 2 - Merge-request delivery tools (Priority: P1)

The platform delivers a spec row as a merge request on its own. It reads discussions, pipelines and approvals, answers review feedback and asks to set auto-merge. Each step uses one tool per GitLab API operation.

**Acceptance Scenarios**:

1. **Given** an open merge request, **When** arbora calls the discussion, pipeline and approval tools, **Then** each reply maps to one typed change-proposal record.
2. **Given** an auto-merge request without an owner approval reference, **When** the tool runs, **Then** it refuses and arms nothing.
3. **Given** a webhook with a valid token, **When** arbora passes it to the normalizer, **Then** one feedback event of one closed kind results.

### Edge Cases

- An auto-merge request with a stale `sha` refuses with `head_mismatch`.
- A resolve call on a resolved discussion writes nothing new.
- A webhook of an unsupported event refuses with `SCM_EVENT_UNSUPPORTED`.

## Requirements

- **FR-001**: The connector declares the `projects` and `issues` sources in its ontology pack. Rows: `CONN-GITLAB-API-R001`.
- **FR-002**: The connector is filed under its fleet name and uses the shared GraphQL client. Rows: `CONN-GITLAB-API-R002`, `CONN-GITLAB-API-R003`.
- **FR-003**: The connector serves one tool per merge-request operation and a webhook normalizer. Rows: `CONN-GITLAB-API-R004`.
- **FR-004**: Served tool schemas never require a nullable field, GraphQL failures return their redacted message and expected parameters, and every GitLab request has a timeout. Rows: `CONN-GITLAB-API-R005`, `CONN-GITLAB-API-R006`, `CONN-GITLAB-API-R007`.
- **FR-005**: The connector serves a person's account lifecycle: exact find, a federated password-less ensure, a state switch for offboarding and a bounded membership, each safe to repeat. Rows: `CONN-GITLAB-API-R009`, `CONN-GITLAB-API-R009.1`, `CONN-GITLAB-API-R009.2`, `CONN-GITLAB-API-R009.3`, `CONN-GITLAB-API-R009.4`.
- **FR-006**: Every served tool carries its declared effect and the configuration reads are closed: every read tool returning configuration or credential-capable data has a closed named output model; value-bearing tools are destructive; every write tool is explicitly declared destructive. Rows: `CONN-GITLAB-API-R010`, `CONN-GITLAB-API-R010.1`, `CONN-GITLAB-API-R010.2`, `CONN-GITLAB-API-R010.3`, `CONN-GITLAB-API-R010.4`.
- **FR-007**: A dry run changes nothing, and only the tools whose GitLab endpoint documents one offer it; asked for anywhere else, it is refused. Rows: `CONN-GITLAB-API-R011`.
- **FR-008**: A created commit carries the message its caller gave. Rows: `CONN-GITLAB-API-R012`.
- **FR-009**: Every operation sends the documented request, accepts the documented reply, and returns whole lists or an error; an uploaded file holds its content; a tool offers only parameters it sends; a list that goes on says so. Rows: `CONN-GITLAB-API-R013`, `CONN-GITLAB-API-R014`, `CONN-GITLAB-API-R015`, `CONN-GITLAB-API-R016`, `CONN-GITLAB-API-R017`.

## Success Criteria

- **SC-001**: The packaged declaration validates, and its tool is a served read-only operation tool. Rows: `CONN-GITLAB-API-R001`.
- **SC-002**: Each of the eleven merge-request operations has exactly one served tool. Rows: `CONN-GITLAB-API-R004.14`.
- **SC-003**: Both merge tools refuse in 100% of calls without an approval reference. Rows: `CONN-GITLAB-API-R004.7`.

## Assumptions

- The SDK provides the change-proposal records, the normalizer protocol and the approval flag of `SCION-SCM`.
- Arbora owns the webhook route, the admission of feedback and the approval receipt.
- The engine owns the delivery records and every merge verdict.

## Why a new spec

This spec is not new. The search `git grep -n -iE "merge request|discussion|pipeline" -- specs` found this spec and the content spec. This spec owns the connector's served GitLab operations. The merge-request tools extend it as rollup `R004`.

## Overlap check

The search `git grep -n -iE "dry.?run|preview" -- specs` found no other row about a dry run. `CONN-GITLAB-API-R010` owns the effect of each tool and stays as it is; `CONN-GITLAB-API-R011` owns the `dry_run` parameter. No row covers the commit body, so `CONN-GITLAB-API-R012` is new.

The search `git grep -n -iE "page|encod|upload|parameter" -- specs` found `CONN-GITLAB-API-CONNECTOR-CONTENT-R006`, which owns the paging fields of the models and stays as it is, and the planned surface rows of the content spec, which add operations. How the existing operations read lists, address objects and upload files had no row, so `CONN-GITLAB-API-R013` to `CONN-GITLAB-API-R017` are new.

## Scope and interfaces

The connector ships `gitlab_api/ontology/ingest_sources.json` and the merge-request operation tools. Non-goals: the webhook route and admission (arbora), merge verdicts (the engine), scheduling and storage.

## Traceability

| Label | Rows | Design section | Test |
|---|---|---|---|
| FR-001 | `CONN-GITLAB-API-R001` | [plan.md](plan.md) | `tests/test_ingest_sources.py::test_declares_ingestible_sources` |
| FR-003 | `CONN-GITLAB-API-R004` | [plan.md](plan.md) | `tests/test_merge_request_served.py::test_served_tools_and_normalizer_round_trip` |
| FR-005 | `CONN-GITLAB-API-R009`, `CONN-GITLAB-API-R009.1`, `CONN-GITLAB-API-R009.2`, `CONN-GITLAB-API-R009.3`, `CONN-GITLAB-API-R009.4` | [plan.md](plan.md) | `tests/test_person_lifecycle_served.py::test_the_four_lifecycle_tools_are_served_and_repeat_safely` |
| FR-006 | `CONN-GITLAB-API-R010`, `CONN-GITLAB-API-R010.1`, `CONN-GITLAB-API-R010.2`, `CONN-GITLAB-API-R010.3`, `CONN-GITLAB-API-R010.4` | [plan.md](plan.md) | `tests/test_served_effects.py::test_the_served_surface_table_is_complete` |
| FR-007 | `CONN-GITLAB-API-R011` | [plan.md](plan.md) | `tests/test_dry_run.py::test_only_documented_endpoints_offer_a_dry_run` |
| FR-008 | `CONN-GITLAB-API-R012` | [plan.md](plan.md) | `tests/test_dry_run.py::test_a_commit_carries_its_message` |
| FR-009 | `CONN-GITLAB-API-R013`, `CONN-GITLAB-API-R014`, `CONN-GITLAB-API-R015`, `CONN-GITLAB-API-R016`, `CONN-GITLAB-API-R017` | [plan.md](plan.md) | `tests/test_every_operation.py::test_the_operation_works_on_every_page` |

## Cross-connector use cases

The person-lifecycle classes the gitlab-api connector serves — the GitLab user, its identity link, the account state and the group and project membership — join with the classes other fleet connectors serve through the identities below. Each competency question joins a class this connector serves with a declared core class the fleet's queries read.

### CQ-1 Which people onboarded as external users hold a membership in which explicitly granted projects?

- Join keys: the onboarded person's identity link — the provider and extern_uid pair gitlab_find_user and gitlab_ensure_federated_user match exactly — joined to the granted project. The connector serves the person as core:IdentityUser, the declared core class for an identity-provider account, and the project as :Project. No membership class between a person and a project is declared in this pack, so the join rides the nearest declared membership: core:memberOfGroup holds the person in a core:IdentityGroup, served as :GitLabGroup, and :partOfGroup ties each explicitly granted :Project to that group.
- OWL: core:IdentityUser rdfs:subClassOf core:Person. core:memberOfGroup rdfs:domain core:IdentityUser ; rdfs:range core:IdentityGroup. :GitLabGroup rdfs:subClassOf core:IdentityGroup. :partOfGroup rdfs:domain :Project ; rdfs:range :GitLabGroup.
- SHACL: every onboarded external user that follows core:memberOfGroup resolves to a declared core:IdentityGroup, and every explicitly granted project that follows :partOfGroup resolves to a declared :GitLabGroup.
- UQL: SELECT ?u ?g ?p WHERE { ?u a core:IdentityUser ; core:memberOfGroup ?g . ?g a gitlab:GitLabGroup . ?p gitlab:partOfGroup ?g ; a gitlab:Project }.

### CQ-2 Which people switched off at offboarding still hold the issues they authored?

- Join keys: the person's user id and the account state the offboarding step sets, carried on the declared core:accountStatus, joined to the issue the person opened through :issueAuthoredBy.
- OWL: core:accountStatus rdfs:domain core:IdentityUser ; rdfs:range xsd:string. :issueAuthoredBy rdfs:subPropertyOf :authoredBy ; rdfs:domain core:Issue ; rdfs:range core:Person.
- SHACL: every issue that follows :issueAuthoredBy resolves to a declared core:Person, and every person gitlab_set_user_state switches off carries that state on the declared core:accountStatus.
- UQL: SELECT ?u ?i WHERE { ?u a core:IdentityUser ; core:accountStatus ?s . ?i a core:Issue ; gitlab:issueAuthoredBy ?u }.

### CQ-3 Which served projects are owned by which people through the projectOwnedBy link?

- Join keys: the served project identity and the person who owns it through :projectOwnedBy, the declared sub-property of core:ownedBy. Offboarding blocks the account and keeps the user's projects, so this join stays traceable after the state switch.
- OWL: :projectOwnedBy rdfs:subPropertyOf core:ownedBy ; rdfs:domain :Project ; rdfs:range core:Person. :Project rdfs:subClassOf core:SoftwareProject.
- SHACL: every served project that follows :projectOwnedBy resolves to a declared core:Person.
- UQL: SELECT ?p ?u WHERE { ?p a gitlab:Project ; gitlab:projectOwnedBy ?u . ?u a core:Person }.
