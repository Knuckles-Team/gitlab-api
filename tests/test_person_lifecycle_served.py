"""Hot-path proof: the four person-lifecycle tools served together (R009).

The served listing holds the four lifecycle tools, each marked as the read or
write its row says, the writes ride the SDK owner-approval declaration, and a
repeat call changes nothing. Mocked HTTP only.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
import requests
from fastmcp import Client
from mcp.shared.exceptions import MCPError
from scion_sdk.connector import build_server

from tests.gitlab_replies import BASE, FakeResponse

PROVIDER = "oidc"
EXTERN_UID = "uid-person-one"
EMAIL = "person-one@example.test"
APPROVAL = {"arbora/approval_ref": "owner-1"}
APPROVAL_REF = "owner-1"

READ_TOOLS = ("gitlab_find_user",)
WRITE_TOOLS = (
    "gitlab_ensure_federated_user",
    "gitlab_set_user_state",
    "gitlab_set_member",
)


class LifecycleGitlab:
    """Routes (verb, url) to canned replies and records every request."""

    def __init__(self, monkeypatch, routes: dict[tuple[str, str], Any]):
        self.routes = routes
        self.calls: list[tuple[str, str, Any, Any]] = []
        for verb in ("get", "put", "post", "delete"):
            monkeypatch.setattr(
                requests.Session, verb, self._make(verb.upper()), raising=True
            )

    def _make(self, verb: str):
        def handler(session, *args, **kwargs):
            url = kwargs.get("url") or (args[0] if args else "")
            self.calls.append(
                (verb, url, kwargs.get("params"), kwargs.get("json"))
            )
            answer = self.routes[(verb, url)]
            if callable(answer):
                answer = answer(**kwargs)
            status, body = answer if isinstance(answer, tuple) else (200, answer)
            return FakeResponse(status, body)

        return handler

    def writes(self) -> list[tuple[str, str, Any, Any]]:
        return [call for call in self.calls if call[0] != "GET"]


async def _call(client: Client, tool: str, args: dict, *, write: bool = False):
    if write:
        # The owner approval is the approval_ref; the injected confirm is the
        # second layer, and a client that cannot elicit sets it true.
        args = {**args, "approval_ref": APPROVAL_REF, "confirm": True}
    return await client.call_tool(
        tool, args, raise_on_error=False, meta=APPROVAL if write else None
    )


# spec: CONN-GITLAB-API-R009
@pytest.mark.spec("CONN-GITLAB-API-R009")
async def test_the_four_lifecycle_tools_are_served_and_repeat_safely(monkeypatch):
    person = {
        "id": 5,
        "username": "person-one",
        "email": EMAIL,
        "state": "blocked",
        "is_admin": False,
        "external": False,
        "identities": [{"provider": PROVIDER, "extern_uid": EXTERN_UID}],
    }

    def users(**kwargs):
        params = kwargs.get("params") or {}
        if params.get("provider") == PROVIDER:
            return [person]
        if params.get("search") == EMAIL:
            return [person]
        return []

    def user_read(**kwargs):
        return person

    def member_read(**kwargs):
        return (404, {"message": "404 Not found"})

    fake = LifecycleGitlab(
        monkeypatch,
        {
            ("GET", f"{BASE}/projects"): [{"id": 1, "name": "test"}],
            ("GET", f"{BASE}/users"): users,
            ("GET", f"{BASE}/users/5"): user_read,
            ("GET", f"{BASE}/groups/9/members/5"): member_read,
        },
    )
    _, mcp = build_server("gitlab_api", command_args=[])
    async with Client(mcp) as client:
        listed = {t.name: t for t in await client.list_tools()}
        for tool in (*READ_TOOLS, *WRITE_TOOLS):
            assert tool in listed, tool
        # Each tool carries the read or write mark its row says.
        for tool in READ_TOOLS:
            assert listed[tool].annotations.read_only_hint is True
            assert "approval_ref" not in listed[tool].input_schema["properties"]
        for tool in WRITE_TOOLS:
            assert listed[tool].annotations.read_only_hint is False
            # The SDK owner-approval declaration rides every lifecycle write.
            assert "approval_ref" in listed[tool].input_schema["properties"]

        # An unapproved write changes nothing.
        with pytest.raises(MCPError, match="approval_required"):
            await client.call_tool(
                "gitlab_set_user_state",
                {"user_id": 5, "state": "active"},
                raise_on_error=False,
            )
        assert fake.writes() == []

        # A repeat read changes nothing.
        first = await _call(client, "gitlab_find_user", {"email": EMAIL})
        second = await _call(client, "gitlab_find_user", {"email": EMAIL})
        assert not first.is_error and not second.is_error
        body = json.loads(first.content[0].text)["data"]
        assert body == json.loads(second.content[0].text)["data"]
        assert fake.writes() == []

        # A repeat write in the held state sends nothing new.
        ensure_args = {
            "username": "person-one",
            "email": EMAIL,
            "name": "Person One",
            "provider": PROVIDER,
            "extern_uid": EXTERN_UID,
        }
        ensure_once = await _call(
            client, "gitlab_ensure_federated_user", ensure_args, write=True
        )
        ensure_twice = await _call(
            client, "gitlab_ensure_federated_user", ensure_args, write=True
        )
        assert not ensure_once.is_error and not ensure_twice.is_error
        assert (
            json.loads(ensure_once.content[0].text)["data"]["result"] == "unchanged"
        )
        assert (
            json.loads(ensure_twice.content[0].text)["data"]["result"] == "unchanged"
        )
        assert fake.writes() == []

        state_once = await _call(
            client,
            "gitlab_set_user_state",
            {"user_id": 5, "state": "blocked"},
            write=True,
        )
        state_twice = await _call(
            client,
            "gitlab_set_user_state",
            {"user_id": 5, "state": "blocked"},
            write=True,
        )
        assert not state_once.is_error and not state_twice.is_error
        assert (
            json.loads(state_once.content[0].text)["data"]["result"] == "unchanged"
        )
        assert (
            json.loads(state_twice.content[0].text)["data"]["result"] == "unchanged"
        )
        assert fake.writes() == []

        member_once = await _call(
            client,
            "gitlab_set_member",
            {
                "scope": "group",
                "scope_id": 9,
                "user_id": 5,
                "access_level": "none",
            },
            write=True,
        )
        member_twice = await _call(
            client,
            "gitlab_set_member",
            {
                "scope": "group",
                "scope_id": 9,
                "user_id": 5,
                "access_level": "none",
            },
            write=True,
        )
        assert not member_once.is_error and not member_twice.is_error
        assert (
            json.loads(member_once.content[0].text)["data"]["result"] == "unchanged"
        )
        assert (
            json.loads(member_twice.content[0].text)["data"]["result"] == "unchanged"
        )
        assert fake.writes() == []
