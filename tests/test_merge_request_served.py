"""Hot-path proof: the merge-request tools served in process (CONN-GITLAB-API-R004.14)."""

from __future__ import annotations

import json

import pytest
from fastmcp import Client
from mcp.shared.exceptions import MCPError
from scion_sdk.connector import build_server

from gitlab_api.scm_events import GitlabEventNormalizer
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
from tests.test_scm_events import PAYLOADS

IDS = {"project_id": PROJECT, "merge_request_iid": IID}


def _routes() -> dict:
    jobs = f"{BASE}/projects/{PROJECT}/pipelines/900/jobs"
    thread = f"{MR_URL}/discussions/d1"
    return {
        ("GET", f"{BASE}/projects"): [],
        ("GET", f"{MR_URL}/discussions"): DISCUSSIONS,
        ("GET", thread): RESOLVED_DISCUSSION,
        ("POST", f"{thread}/notes"): {"id": 99, "body": "ok"},
        ("GET", f"{MR_URL}/pipelines"): PIPELINES,
        ("GET", jobs): JOBS,
        ("GET", MR_URL): MERGE_REQUEST,
        ("PUT", MR_URL): {**MERGE_REQUEST, "state": "closed"},
        ("PUT", f"{MR_URL}/merge"): lambda b: (
            (409, {"message": "sha"}) if b["sha"] != HEAD else MERGE_REQUEST
        ),
        ("GET", f"{MR_URL}/approval_state"): APPROVALS,
    }


APPROVAL = {"arbora/approval_ref": "owner-1"}


async def _call(
    client: Client,
    tool: str,
    args: dict,
    *,
    approved: bool = False,
    write: bool = False,
):
    if write:
        # The owner approval is the approval_ref; the injected confirm is the
        # second layer every declared write now carries (R010.1), and a client
        # that cannot elicit sets it true.
        args = {**args, "approval_ref": "owner-1", "confirm": True}
    meta = APPROVAL if approved or write else None
    return await client.call_tool(tool, args, raise_on_error=False, meta=meta)


@pytest.mark.spec("CONN-GITLAB-API-R004.14")
@pytest.mark.anyio
async def test_served_tools_and_normalizer_round_trip(monkeypatch):
    fake = FakeGitlab(monkeypatch, _routes())
    _, mcp = build_server("gitlab_api", command_args=[])
    async with Client(mcp) as client:
        listed = {t.name for t in await client.list_tools()}
        # The four reads below are served destructive like every write-class
        # tool (R010.2): their calls carry the approval meta the admission
        # layer requires of a destructive call, and the three whose served
        # schema carries the injected confirm pass it; gitlab_get_project_
        # merge_request registers from its plain GET method, so it has no
        # confirm parameter. gitlab_get_pipeline_jobs stays a plain read.
        destructive_reads = {
            "gitlab_get_project_merge_request",
            "gitlab_get_merge_request_discussions",
            "gitlab_get_merge_request_pipelines",
            "gitlab_get_approval_state_merge_requests",
        }
        for tool, args in (
            ("gitlab_get_project_merge_request", IDS),
            ("gitlab_get_merge_request_discussions", {**IDS, "confirm": True}),
            (
                "gitlab_resolve_merge_request_discussion",
                {**IDS, "discussion_id": "d1"},
            ),
            (
                "gitlab_create_merge_request_discussion_note",
                {**IDS, "discussion_id": "d1", "body": "ok"},
            ),
            ("gitlab_get_merge_request_pipelines", {**IDS, "confirm": True}),
            (
                "gitlab_get_pipeline_jobs",
                {"project_id": PROJECT, "pipeline_id": 900},
            ),
            ("gitlab_mark_merge_request_ready", {**IDS}),
            ("gitlab_get_approval_state_merge_requests", {**IDS, "confirm": True}),
        ):
            assert tool in listed, tool
            result = await _call(
                client,
                tool,
                args,
                write="merge_request_" in tool and not tool.startswith("gitlab_get"),
                approved=tool in destructive_reads,
            )
            assert not result.is_error, (tool, result)
        before = len(fake.writes())
        with pytest.raises(MCPError, match="approval_required"):
            await _call(
                client,
                "gitlab_set_merge_request_auto_merge",
                {**IDS, "sha": HEAD},
                approved=False,
            )
        assert len(fake.writes()) == before
        armed = await _call(
            client,
            "gitlab_set_merge_request_auto_merge",
            {**IDS, "sha": HEAD},
            write=True,
        )
        assert not armed.is_error
        assert len(fake.writes()) == before + 1
        stale = await _call(
            client,
            "gitlab_set_merge_request_auto_merge",
            {**IDS, "sha": OTHER_HEAD},
            write=True,
        )
        assert stale.is_error
        assert "head_mismatch" in str(stale.content)
    normalizer = GitlabEventNormalizer()
    for name, (payload, kind) in PAYLOADS.items():
        event = normalizer.normalize(
            {"X-Gitlab-Event-UUID": name}, json.dumps(payload).encode()
        )
        assert event.kind == kind
