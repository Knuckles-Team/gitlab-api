"""Owner and assignee edges declared on the ingest sources (CONN-GITLAB-API-CONNECTOR-CONTENT-R005)."""

from __future__ import annotations

from pathlib import Path

import pytest
from scion_sdk.ingest.live_declaration import load_declaration
from scion_sdk.ingest.source_sync import _edges

import gitlab_api

ONTOLOGY = Path(gitlab_api.__file__).parent / "ontology" / "gitlab.ttl"


def _declaration():
    return load_declaration("gitlab_api")


def _domain_and_range(name: str) -> tuple[str, str]:
    block = ONTOLOGY.read_text(encoding="utf-8").split(
        f"\n:{name} a owl:ObjectProperty"
    )[1]
    block = block.split(" .\n")[0]
    import re

    def term(kind: str) -> str:
        return re.search(rf"rdfs:{kind} (?:core)?:(\w+)", block).group(1)

    return term("domain"), term("range")


def _no_refusal(record_id: str, code: str, contract: str) -> None:
    """The SDK reports a refused link key here; these records carry only valid keys."""
    raise AssertionError(f"link key refused for {record_id}: {code} ({contract})")


@pytest.mark.spec("CONN-GITLAB-API-CONNECTOR-CONTENT-R005")
def test_every_declared_edge_is_an_ontology_property_of_its_record_type() -> None:
    declaration = _declaration()
    seen = set()
    for source in declaration.sources:
        for edge in source.edges:
            assert _domain_and_range(edge.relationship) == (
                source.record_type,
                edge.target_type,
            )
            assert edge.target_type in declaration.schema_mappings
            seen.add((source.source_id, edge.relationship))
    assert seen == {
        ("issues", "issueAuthoredBy"),
        ("issues", "issueAssignedTo"),
        ("projects", "projectOwnedBy"),
        ("projects", "partOfGroup"),
    }


@pytest.mark.spec("CONN-GITLAB-API-CONNECTOR-CONTENT-R005")
def test_project_and_issue_references_become_owner_and_assignee_edges() -> None:
    declaration = _declaration()
    project = {
        "id": 213,
        "owner": {"id": 5, "username": "ann", "name": "Ann"},
        "namespace": {"id": 9, "full_path": "homelab"},
    }
    issue = {
        "id": 2,
        "author": {"id": 5, "username": "ann"},
        "assignees": [{"id": 6, "username": "bob"}, {"id": 5}],
    }
    projects = {
        (r.relationship, r.target)
        for _, r in _edges("213", project, declaration.source("projects"), _no_refusal)
    }
    issues = {
        (r.relationship, r.target)
        for _, r in _edges("2", issue, declaration.source("issues"), _no_refusal)
    }
    assert projects == {("projectOwnedBy", "user:5"), ("partOfGroup", "group:9")}
    assert issues == {
        ("issueAuthoredBy", "user:5"),
        ("issueAssignedTo", "user:6"),
        ("issueAssignedTo", "user:5"),
    }
    owner = next(
        t
        for t, r in _edges("213", project, declaration.source("projects"), _no_refusal)
        if r.relationship == "projectOwnedBy"
    )
    assert owner.node_type == "Person" and owner.properties == {
        "name": "Ann",
        "username": "ann",
    }
