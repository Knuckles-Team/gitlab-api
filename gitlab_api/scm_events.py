"""Normalize GitLab webhook deliveries to SDK feedback events.

One pure class with a mapping table. The delivery proves itself with the
shared-token scheme before it reaches the normalizer (``scion_sdk.scm``).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from scion_sdk.scm import ChangeProposalRef, ScmFeedbackEvent, ScmWebhookRefused

__all__ = ["GitlabEventNormalizer"]

_MERGE_REQUEST_ACTIONS = {
    "merge": "proposal_merged",
    "close": "proposal_closed",
    "reopen": "proposal_reopened",
}
_ZERO_SHA = "0" * 40


def _header(headers: Mapping[str, str], name: str) -> str | None:
    for key, value in headers.items():
        if key.lower() == name:
            return value
    return None


def _unsupported(what: str) -> ScmWebhookRefused:
    return ScmWebhookRefused(
        "SCM_EVENT_UNSUPPORTED", f"GitLab event {what} is not supported"
    )


def _proposal(
    project: Mapping[str, Any], attributes: Mapping[str, Any], user: Mapping[str, Any]
) -> ChangeProposalRef:
    last = attributes.get("last_commit") or {}
    return ChangeProposalRef(
        provider="gitlab",
        repository=str(project.get("path_with_namespace") or project.get("id")),
        number=int(attributes.get("iid") or 1),
        head_sha=str(last.get("id") or attributes.get("sha") or _ZERO_SHA),
        base_ref=str(attributes.get("target_branch") or "unknown"),
        state=str(attributes.get("state") or "opened"),
        author=str(user.get("username") or "unknown"),
        changed_lines=0,
    )


class GitlabEventNormalizer:
    """Map GitLab webhook payloads onto the closed feedback kinds."""

    provider = "gitlab"

    def normalize(self, headers: Mapping[str, str], body: bytes) -> ScmFeedbackEvent:
        payload = json.loads(body)
        kind, proposal = self._classify(payload)
        user = payload.get("user") or {}
        actor = str(user.get("username") or payload.get("user_username") or "unknown")
        event_id = _header(headers, "x-gitlab-event-uuid") or _header(
            headers, "idempotency-key"
        )
        if not event_id:
            raise _unsupported("without an event uuid")
        return ScmFeedbackEvent(
            event_id=event_id,
            provider=self.provider,
            kind=kind,
            proposal=proposal,
            actor=actor,
            actor_kind="automated" if user.get("bot") else "person",
            at=datetime.now(UTC),
            body_digest=hashlib.sha256(body).hexdigest(),
        )

    def _classify(self, payload: Mapping[str, Any]) -> tuple[str, ChangeProposalRef]:
        project = payload.get("project") or {}
        user = payload.get("user") or {}
        attributes = payload.get("object_attributes") or {}
        event = payload.get("object_kind") or payload.get("event_type")
        if event == "merge_request":
            action = attributes.get("action")
            if action in _MERGE_REQUEST_ACTIONS:
                kind = _MERGE_REQUEST_ACTIONS[action]
            elif action == "approved":
                kind = "review_submitted"
            elif action == "update" and "oldrev" in attributes:
                kind = "head_pushed"
            else:
                raise _unsupported(f"merge_request/{action}")
            return kind, _proposal(project, attributes, user)
        if event == "note":
            mr = payload.get("merge_request")
            if not mr or attributes.get("noteable_type") != "MergeRequest":
                raise _unsupported("note")
            kind = (
                "review_comment"
                if attributes.get("type") == "DiffNote"
                else "conversation_comment"
            )
            return kind, _proposal(project, mr, user)
        if event == "pipeline":
            if attributes.get("status") not in {"success", "failed", "canceled"}:
                raise _unsupported("pipeline/unfinished")
            mr = payload.get("merge_request") or {}
            merged = {**mr, "sha": attributes.get("sha")}
            return "check_changed", _proposal(project, merged, user)
        if event == "push":
            head = payload.get("checkout_sha") or payload.get("after")
            if not head or head == _ZERO_SHA:
                raise _unsupported("push/delete")
            attrs = {
                "sha": head,
                "target_branch": str(payload.get("ref", "")).removeprefix(
                    "refs/heads/"
                ),
            }
            return "head_pushed", _proposal(
                project, attrs, {"username": payload.get("user_username")}
            )
        raise _unsupported(str(event))
