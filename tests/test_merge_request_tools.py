"""Merge-request delivery tools (CONN-GITLAB-API-R004.1 to R004.13)."""

from __future__ import annotations

import pytest
from scion_sdk.exceptions import ParameterError
from scion_sdk.scm import ChangeProposalRef

import gitlab_api
from gitlab_api import connector_sources
from gitlab_api.scm_records import (
    to_change_proposal_ref,
    to_check_run_record,
    to_review_record,
    to_review_thread_record,
)
from tests.gitlab_replies import (
    APPROVALS,
    BASE,
    DISCUSSIONS,
    HEAD,
    IID,
    JOBS,
    MERGE_REQUEST,
    MR_URL,
    OTHER_HEAD,
    PIPELINES,
    PROJECT,
    RESOLVED_DISCUSSION,
    FakeGitlab,
)


@pytest.fixture
def api():
    return gitlab_api.Api(url=BASE, token="t")  # type: ignore[attr-defined]


def _proposal() -> ChangeProposalRef:
    return to_change_proposal_ref(MERGE_REQUEST)


@pytest.mark.spec("CONN-GITLAB-API-R004.1")
def test_get_merge_request_maps_to_change_proposal_ref(api, monkeypatch):
    FakeGitlab(monkeypatch, {("GET", MR_URL): MERGE_REQUEST})
    reply = api.get_project_merge_request(project_id=PROJECT, merge_request_iid=IID)
    served = reply.data.model_dump()
    assert served["sha"] == HEAD and served["target_branch"] == "main"
    assert served["draft"] is True and served["detailed_merge_status"]
    assert str(served["changes_count"]) == "2"
    ref = to_change_proposal_ref(reply.response.json())
    assert ref.head_sha == HEAD and ref.number == IID and ref.base_ref == "main"
    assert ref.repository == "group/proj" and ref.changed_lines == 14
    assert ref.state == "opened" and ref.author == "alice"


@pytest.mark.spec("CONN-GITLAB-API-R004.2")
def test_discussions_map_to_review_threads(api, monkeypatch):
    FakeGitlab(monkeypatch, {("GET", f"{MR_URL}/discussions"): DISCUSSIONS})
    reply = api.get_merge_request_discussions(
        project_id=PROJECT, merge_request_iid=IID, page=1, per_page=50
    )
    threads = [to_review_thread_record(d, _proposal()) for d in reply.data]
    assert threads[1] is None  # an individual note is not a resolvable thread
    thread = threads[0]
    assert thread.path == "src/a.py" and thread.line == 14
    assert thread.resolved is False and thread.comments == ("11", "12")
    assert reply.data[0]["notes"][0]["author"]["bot"] is True


@pytest.mark.spec("CONN-GITLAB-API-R004.3")
def test_resolve_discussion_is_idempotent(api, monkeypatch):
    url = f"{MR_URL}/discussions/d1"
    state = {"resolved": False}

    def put(body):
        state["resolved"] = True
        return RESOLVED_DISCUSSION

    def get(_body):
        if state["resolved"]:
            return RESOLVED_DISCUSSION
        return {
            "id": "d1",
            "notes": [{"id": 11, "resolvable": True, "resolved": False}],
        }

    fake = FakeGitlab(monkeypatch, {("GET", url): get, ("PUT", url): put})
    first = api.resolve_merge_request_discussion(
        project_id=PROJECT, merge_request_iid=IID, discussion_id="d1"
    )
    second = api.resolve_merge_request_discussion(
        project_id=PROJECT, merge_request_iid=IID, discussion_id="d1"
    )
    assert first.data == second.data
    assert [c[2] for c in fake.writes()] == [{"resolved": True}]


@pytest.mark.spec("CONN-GITLAB-API-R004.4")
def test_discussion_reply_bounds_the_body(api, monkeypatch):
    url = f"{MR_URL}/discussions/d1/notes"
    fake = FakeGitlab(monkeypatch, {("POST", url): {"id": 99, "body": "ok"}})
    done = api.create_merge_request_discussion_note(
        project_id=PROJECT, merge_request_iid=IID, discussion_id="d1", body="ok"
    )
    assert done.data["id"] == 99 and len(fake.writes()) == 1
    with pytest.raises(ParameterError, match="oversized"):
        api.create_merge_request_discussion_note(
            project_id=PROJECT,
            merge_request_iid=IID,
            discussion_id="d1",
            body="x" * 1_000_001,
        )
    assert len(fake.writes()) == 1


@pytest.mark.spec("CONN-GITLAB-API-R004.5")
def test_merge_request_pipelines_map_to_check_runs(api, monkeypatch):
    FakeGitlab(monkeypatch, {("GET", f"{MR_URL}/pipelines"): PIPELINES})
    reply = api.get_merge_request_pipelines(project_id=PROJECT, merge_request_iid=IID)
    record = to_check_run_record(reply.data[0], _proposal())
    assert record.head_sha == HEAD and record.conclusion == "success"
    assert record.url.endswith("/pipelines/900")


@pytest.mark.spec("CONN-GITLAB-API-R004.6")
def test_pipeline_jobs_map_to_check_runs(api, monkeypatch):
    url = f"{BASE}/projects/{PROJECT}/pipelines/900/jobs"
    FakeGitlab(monkeypatch, {("GET", url): JOBS})
    reply = api.get_pipeline_jobs(project_id=PROJECT, pipeline_id=900)
    record = to_check_run_record(reply.response.json()[0], _proposal())
    assert record.name == "lint" and record.conclusion == "failed"
    assert record.head_sha == HEAD


@pytest.mark.spec("CONN-GITLAB-API-R004.7")
def test_auto_merge_needs_approval_ref_and_matching_sha(api, monkeypatch):
    url = f"{MR_URL}/merge"
    armed = {**MERGE_REQUEST, "merge_when_pipeline_succeeds": True}

    def put(body):
        if body["sha"] != HEAD:
            return 409, {"message": "SHA does not match HEAD of source branch"}
        return armed

    fake = FakeGitlab(monkeypatch, {("PUT", url): put})
    done = api.set_merge_request_auto_merge(
        project_id=PROJECT, merge_request_iid=IID, sha=HEAD
    )
    assert fake.writes()[0][2] == {"merge_when_pipeline_succeeds": True, "sha": HEAD}
    assert done.data.model_dump()["merge_when_pipeline_succeeds"] is True
    with pytest.raises(ParameterError, match="head_mismatch"):
        api.set_merge_request_auto_merge(
            project_id=PROJECT, merge_request_iid=IID, sha=OTHER_HEAD
        )
    assert (
        gitlab_api.OWNER_APPROVAL_OPERATIONS.count("set_merge_request_auto_merge") == 1
    )
    assert "accept_merge_request" in gitlab_api.OWNER_APPROVAL_OPERATIONS


@pytest.mark.spec("CONN-GITLAB-API-R004.8")
def test_cancel_auto_merge_needs_no_approval(api, monkeypatch):
    url = f"{MR_URL}/cancel_merge_when_pipeline_succeeds"
    FakeGitlab(monkeypatch, {("POST", url): MERGE_REQUEST})
    done = api.cancel_merge_when_pipeline_succeeds(
        project_id=PROJECT, merge_request_iid=IID
    )
    assert done.data.model_dump().get("merge_when_pipeline_succeeds") is None
    assert (
        "cancel_merge_when_pipeline_succeeds"
        not in gitlab_api.OWNER_APPROVAL_OPERATIONS
    )


@pytest.mark.spec("CONN-GITLAB-API-R004.9")
def test_close_merge_request_is_destructive_and_idempotent(api, monkeypatch):
    state = {"state": "opened"}

    def get(_body):
        return {**MERGE_REQUEST, "state": state["state"]}

    def put(body):
        assert body == {"state_event": "close"}
        state["state"] = "closed"
        return {**MERGE_REQUEST, "state": "closed"}

    fake = FakeGitlab(monkeypatch, {("GET", MR_URL): get, ("PUT", MR_URL): put})
    first = api.close_merge_request(project_id=PROJECT, merge_request_iid=IID)
    second = api.close_merge_request(project_id=PROJECT, merge_request_iid=IID)
    assert first.data.state == second.data.state == "closed"
    assert len(fake.writes()) == 1


@pytest.mark.spec("CONN-GITLAB-API-R004.10")
def test_mark_ready_is_idempotent(api, monkeypatch):
    state = {"title": "Draft: add the thing"}

    def get(_body):
        return {**MERGE_REQUEST, "title": state["title"]}

    def put(body):
        state["title"] = body["title"]
        return {**MERGE_REQUEST, "title": state["title"], "draft": False}

    fake = FakeGitlab(monkeypatch, {("GET", MR_URL): get, ("PUT", MR_URL): put})
    api.mark_merge_request_ready(project_id=PROJECT, merge_request_iid=IID)
    again = api.mark_merge_request_ready(project_id=PROJECT, merge_request_iid=IID)
    assert state["title"] == "add the thing" and again.data.title == "add the thing"
    assert [c[2] for c in fake.writes()] == [{"title": "add the thing"}]


@pytest.mark.spec("CONN-GITLAB-API-R004.11")
def test_approvals_map_to_review_records(api, monkeypatch):
    FakeGitlab(
        monkeypatch,
        {
            ("GET", f"{MR_URL}/approval_state"): APPROVALS,
            ("GET", f"{MR_URL}/approvals"): APPROVALS,
        },
    )
    reply = api.get_approval_state_merge_requests(
        project_id=PROJECT, merge_request_iid=IID
    )
    records = to_review_record(reply.response.json(), _proposal())
    assert [(r.reviewer, r.state, r.reviewer_kind) for r in records] == [
        ("bob", "approved", "person")
    ]
    assert records[0].commit_sha == HEAD


@pytest.mark.spec("CONN-GITLAB-API-R004.13")
def test_delivery_records_map_to_shared_classes():
    mappings = connector_sources.SCHEMA_MAPPINGS
    expected = {
        "MergeRequest": "MergeRequest",
        "Review": "Review",
        "ReviewThread": "ReviewThread",
        "Pipeline": "PipelineRun",
        "Job": "PipelineJob",
    }
    for name, cls in expected.items():
        assert mappings[name]["ontology_class"] == cls, name
    assert all(m["ontology_class"] for m in mappings.values())
    ttl = connector_sources.__file__.rsplit("/", 1)[0] + "/ontology/gitlab.ttl"
    text = open(ttl).read()
    for cls in ("MergeRequest", "Review", "ReviewThread", "PipelineJob"):
        assert f"\n:{cls} a owl:Class" not in text, f"{cls} is redeclared"
