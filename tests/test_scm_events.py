"""GitLab webhook events map to feedback kinds (CONN-GITLAB-API-R004.12)."""

from __future__ import annotations

import json

import pytest
from scion_sdk.scm import ScmEventNormalizer, ScmWebhookRefused, verify_webhook

from gitlab_api.scm_events import GitlabEventNormalizer

SHA = "c" * 40
PROJECT = {"id": 7, "path_with_namespace": "group/proj"}
USER = {"username": "alice"}


def _mr(action: str, **extra) -> dict:
    return {
        "object_kind": "merge_request",
        "user": USER,
        "project": PROJECT,
        "object_attributes": {
            "iid": 12,
            "action": action,
            "state": "opened",
            "target_branch": "main",
            "last_commit": {"id": SHA},
            **extra,
        },
    }


def _note(kind: str | None) -> dict:
    return {
        "object_kind": "note",
        "user": USER,
        "project": PROJECT,
        "object_attributes": {"noteable_type": "MergeRequest", "type": kind},
        "merge_request": {
            "iid": 12,
            "target_branch": "main",
            "last_commit": {"id": SHA},
        },
    }


PAYLOADS = {
    "merge": (_mr("merge"), "proposal_merged"),
    "close": (_mr("close"), "proposal_closed"),
    "reopen": (_mr("reopen"), "proposal_reopened"),
    "update-with-commits": (_mr("update", oldrev="d" * 40), "head_pushed"),
    "approved": (_mr("approved"), "review_submitted"),
    "diff-note": (_note("DiffNote"), "review_comment"),
    "plain-note": (_note(None), "conversation_comment"),
    "pipeline": (
        {
            "object_kind": "pipeline",
            "user": USER,
            "project": PROJECT,
            "object_attributes": {"status": "success", "sha": SHA},
            "merge_request": {"iid": 12, "target_branch": "main"},
        },
        "check_changed",
    ),
    "push": (
        {
            "object_kind": "push",
            "user_username": "alice",
            "project": PROJECT,
            "checkout_sha": SHA,
            "ref": "refs/heads/main",
        },
        "head_pushed",
    ),
}


def _headers(uuid: str = "evt-1") -> dict[str, str]:
    return {"X-Gitlab-Event-UUID": uuid}


@pytest.mark.spec("CONN-GITLAB-API-R004.12")
@pytest.mark.parametrize("name", PAYLOADS)
def test_each_event_maps_to_one_feedback_kind(name):
    payload, kind = PAYLOADS[name]
    body = json.dumps(payload).encode()
    normalizer = GitlabEventNormalizer()
    assert isinstance(normalizer, ScmEventNormalizer)
    event = normalizer.normalize(_headers(f"uuid-{name}"), body)
    assert event.kind == kind
    assert event.event_id == f"uuid-{name}"
    assert event.provider == "gitlab" and event.proposal.repository == "group/proj"
    assert len(event.body_digest) == 64


@pytest.mark.spec("CONN-GITLAB-API-R004.12")
def test_unsupported_events_and_bad_tokens_refuse(monkeypatch):
    normalizer = GitlabEventNormalizer()
    for payload in (
        {"object_kind": "wiki_page", "project": PROJECT},
        _mr("update"),  # an update without new commits
        {**_mr("open"), "object_kind": "merge_request"},
    ):
        with pytest.raises(ScmWebhookRefused) as err:
            normalizer.normalize(_headers(), json.dumps(payload).encode())
        assert err.value.code == "SCM_EVENT_UNSUPPORTED"
    monkeypatch.setenv("TEST_HOOK_SECRET", "s3cret")
    verify_webhook(
        "shared_token", "env://TEST_HOOK_SECRET", {"X-Gitlab-Token": "s3cret"}, b""
    )
    with pytest.raises(ScmWebhookRefused) as err:
        verify_webhook(
            "shared_token", "env://TEST_HOOK_SECRET", {"X-Gitlab-Token": "no"}, b""
        )
    assert err.value.code == "SCM_SIGNATURE_INVALID"
