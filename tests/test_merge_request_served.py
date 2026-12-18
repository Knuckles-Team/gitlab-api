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


async def _call(
    client: Client,
    tool: str,
    args: dict,
    verifier,
    *,
    write: bool = False,
):
    """Call a tool; a write carries an SDK test approval bound to exactly this call."""
    meta = None
    if write:
        reference = verifier.issue(tool, args)
        # The tool states it is owner-approved by the argument; the serving
        # gate redeems the same reference from the request metadata.
        args = {**args, "approval_ref": reference}
        meta = {"arbora/approval_ref": reference}
    return await client.call_tool(tool, args, raise_on_error=False, meta=meta)


@pytest.mark.spec("CONN-GITLAB-API-R004.14")
@pytest.mark.anyio
async def test_served_tools_and_normalizer_round_trip(monkeypatch, approval_verifier):
    fake = FakeGitlab(monkeypatch, _routes())
    _, mcp = build_server("gitlab_api", command_args=[])
    async with Client(mcp) as client:
        listed = {t.name for t in await client.list_tools()}
        for tool, args in (
            ("gitlab_get_project_merge_request", IDS),
            ("gitlab_get_merge_request_discussions", IDS),
            (
                "gitlab_resolve_merge_request_discussion",
                {**IDS, "discussion_id": "d1"},
            ),
            (
                "gitlab_create_merge_request_discussion_note",
                {**IDS, "discussion_id": "d1", "body": "ok"},
            ),
            ("gitlab_get_merge_request_pipelines", IDS),
            (
                "gitlab_get_pipeline_jobs",
                {"project_id": PROJECT, "pipeline_id": 900},
            ),
            ("gitlab_mark_merge_request_ready", {**IDS}),
            ("gitlab_get_approval_state_merge_requests", IDS),
        ):
            assert tool in listed, tool
            result = await _call(
                client,
                tool,
                args,
                approval_verifier,
                write="merge_request_" in tool and not tool.startswith("gitlab_get"),
            )
            assert not result.is_error, (tool, result)
        before = len(fake.writes())
        with pytest.raises(MCPError, match="approval_required"):
            await _call(
                client,
                "gitlab_set_merge_request_auto_merge",
                {**IDS, "sha": HEAD},
                approval_verifier,
            )
        assert len(fake.writes()) == before
        armed = await _call(
            client,
            "gitlab_set_merge_request_auto_merge",
            {**IDS, "sha": HEAD},
            approval_verifier,
            write=True,
        )
        assert not armed.is_error
        assert len(fake.writes()) == before + 1
        stale = await _call(
            client,
            "gitlab_set_merge_request_auto_merge",
            {**IDS, "sha": OTHER_HEAD},
            approval_verifier,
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
