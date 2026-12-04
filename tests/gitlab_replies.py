"""Recorded GitLab replies and a fake HTTP session for the merge-request tools."""

from __future__ import annotations

import json
from typing import Any

import requests

HEAD = "a" * 40
OTHER_HEAD = "b" * 40
PROJECT = 7
IID = 12
BASE = "http://test.gitlab.com/api/v4"
MR_URL = f"{BASE}/projects/{PROJECT}/merge_requests/{IID}"

MERGE_REQUEST: dict[str, Any] = {
    "id": 501,
    "iid": IID,
    "project_id": PROJECT,
    "title": "Draft: add the thing",
    "state": "opened",
    "draft": True,
    "sha": HEAD,
    "target_branch": "main",
    "source_branch": "feature",
    "detailed_merge_status": "not_approved",
    "changes_count": "2",
    "author": {"id": 3, "username": "alice"},
    "references": {"full": "group/proj!12"},
    "web_url": "http://test.gitlab.com/group/proj/-/merge_requests/12",
    "diff_stats": {"additions": 10, "deletions": 4},
}

DISCUSSIONS = [
    {
        "id": "d1",
        "individual_note": False,
        "notes": [
            {
                "id": 11,
                "resolvable": True,
                "resolved": False,
                "author": {"id": 9, "username": "review_bot", "bot": True},
                "position": {"new_path": "src/a.py", "new_line": 14},
            },
            {"id": 12, "resolvable": True, "resolved": False},
        ],
    },
    {
        "id": "d2",
        "individual_note": True,
        "notes": [{"id": 13, "resolvable": False, "system": False}],
    },
]

RESOLVED_DISCUSSION = {
    "id": "d1",
    "notes": [{"id": 11, "resolvable": True, "resolved": True}],
}

PIPELINES = [
    {
        "id": 900,
        "sha": HEAD,
        "status": "success",
        "web_url": "http://test.gitlab.com/group/proj/-/pipelines/900",
    }
]

JOBS = [
    {
        "id": 31,
        "name": "lint",
        "status": "failed",
        "web_url": "http://test.gitlab.com/group/proj/-/jobs/31",
        "commit": {"id": HEAD},
    }
]

APPROVALS = {
    "approved_by": [
        {
            "user": {"id": 5, "username": "bob"},
            "approved_at": "2026-12-01T10:00:00Z",
        }
    ]
}

MERGED_AFTER_ARM = {
    **MERGE_REQUEST,
    "draft": False,
    "merge_when_pipeline_succeeds": True,
}


class FakeResponse(requests.Response):
    def __init__(self, status: int, body: Any):
        super().__init__()
        self.status_code = status
        self._content = json.dumps(body).encode()
        self.headers["X-Total-Pages"] = "1"
        self.headers["Content-Type"] = "application/json"


class FakeGitlab:
    """Routes (method, url) to canned replies and records every request."""

    def __init__(self, monkeypatch, routes: dict[tuple[str, str], Any]):
        self.routes = routes
        self.calls: list[tuple[str, str, Any]] = []
        for verb in ("get", "put", "post", "delete"):
            monkeypatch.setattr(
                requests.Session, verb, self._make(verb.upper()), raising=True
            )

    def _make(self, verb: str):
        def handler(session, *args, **kwargs):
            url = kwargs.get("url") or (args[0] if args else "")
            self.calls.append((verb, url, kwargs.get("json")))
            answer = self.routes[(verb, url)]
            if callable(answer):
                answer = answer(kwargs.get("json"))
            status, body = answer if isinstance(answer, tuple) else (200, answer)
            return FakeResponse(status, body)

        return handler

    def writes(self) -> list[tuple[str, str, Any]]:
        return [c for c in self.calls if c[0] != "GET"]
