"""Map GitLab replies to the SDK change-proposal records.

Pure functions over decoded GitLab JSON; no I/O. The records are the frozen
types of ``scion_sdk.scm``: a change proposal at one head, a review thread, a
check run and a review decision.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from scion_sdk.scm import (
    ChangeProposalRef,
    CheckRunRecord,
    ReviewRecord,
    ReviewThreadRecord,
)

__all__ = [
    "to_change_proposal_ref",
    "to_check_run_record",
    "to_review_record",
    "to_review_thread_record",
]

PROVIDER = "gitlab"
_SHA = re.compile(r"^[0-9a-f]{40,64}$")


def _repository(reply: Mapping[str, Any]) -> str:
    full = (reply.get("references") or {}).get("full")
    if full:
        return str(full).rsplit("!", 1)[0]
    web = str(reply.get("web_url") or "")
    match = re.match(r"https?://[^/]+/(.+?)/-/merge_requests/\d+", web)
    return match.group(1) if match else str(reply.get("project_id"))


def _changed_lines(reply: Mapping[str, Any]) -> int:
    stats = reply.get("diff_stats")
    if isinstance(stats, Mapping):
        return int(stats.get("additions", 0)) + int(stats.get("deletions", 0))
    total = 0
    for change in reply.get("changes") or []:
        for line in str(change.get("diff") or "").splitlines():
            if line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                total += 1
    return total


def to_change_proposal_ref(
    reply: Mapping[str, Any], *, repository: str | None = None
) -> ChangeProposalRef:
    """A merge request reply as a ``ChangeProposalRef`` at its head commit."""
    author = reply.get("author") or {}
    return ChangeProposalRef(
        provider=PROVIDER,
        repository=repository or _repository(reply),
        number=int(reply["iid"]),
        head_sha=str(reply["sha"]),
        base_ref=str(reply["target_branch"]),
        state=str(reply["state"]),
        author=str(author.get("username") or "unknown"),
        changed_lines=_changed_lines(reply),
    )


def _timestamp(value: Any) -> datetime:
    text = str(value or "").replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return datetime.fromtimestamp(0, UTC)


def to_review_thread_record(
    discussion: Mapping[str, Any], proposal: ChangeProposalRef
) -> ReviewThreadRecord | None:
    """A resolvable diff discussion as a ``ReviewThreadRecord``; others map to None."""
    notes = [n for n in discussion.get("notes") or [] if not n.get("system")]
    first = next((n for n in notes if n.get("resolvable")), None)
    if first is None:
        return None
    position = first.get("position") or {}
    return ReviewThreadRecord(
        id=str(discussion["id"]),
        proposal=proposal,
        path=str(position.get("new_path") or position.get("old_path") or "unknown"),
        line=int(position.get("new_line") or position.get("old_line") or 1),
        resolved=all(n.get("resolved", False) for n in notes if n.get("resolvable")),
        comments=tuple(str(n["id"]) for n in notes),
    )


def reviewer_kind(user: Mapping[str, Any]) -> str:
    """``automated`` for a bot user, ``person`` otherwise."""
    if user.get("bot") or str(user.get("username") or "").endswith("_bot"):
        return "automated"
    return "person"


def to_check_run_record(
    item: Mapping[str, Any], proposal: ChangeProposalRef, *, sha: str | None = None
) -> CheckRunRecord:
    """A pipeline or a pipeline job as a ``CheckRunRecord`` on the proposal head."""
    head = sha or str(
        item.get("sha") or (item.get("commit") or {}).get("id") or proposal.head_sha
    )
    if not _SHA.match(head):
        head = proposal.head_sha
    status = str(item.get("status") or "unknown")
    finished = status in {"success", "failed", "canceled", "skipped"}
    return CheckRunRecord(
        id=str(item["id"]),
        proposal=proposal,
        head_sha=head,
        name=str(item.get("name") or f"pipeline {item['id']}"),
        status="completed" if finished else status,
        conclusion=status if finished else "pending",
        url=str(item.get("web_url") or "https://gitlab.invalid/unknown"),
    )


def to_review_record(
    approval: Mapping[str, Any], proposal: ChangeProposalRef
) -> list[ReviewRecord]:
    """One ``ReviewRecord`` (state ``approved``) per approver of an approval reply."""
    records = []
    for entry in approval.get("approved_by") or []:
        user = entry.get("user") or entry
        records.append(
            ReviewRecord(
                id=f"{proposal.number}:{user['id']}",
                proposal=proposal,
                reviewer=str(user["username"]),
                reviewer_kind=reviewer_kind(user),
                state="approved",
                commit_sha=proposal.head_sha,
                submitted_at=_timestamp(entry.get("approved_at")),
                run_key=f"gitlab-approval:{proposal.repository}:{proposal.number}",
            )
        )
    return records
