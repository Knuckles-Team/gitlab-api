"""Hot-path proof: the person-lifecycle tools (CONN-GITLAB-API-R009.1 to .4).

Mocked HTTP only: a fake session routes every GitLab REST call to a canned
reply and records each request, so the tests prove what the tools send and
what they refuse without reaching a live service.
"""

from __future__ import annotations

import json
import re
from typing import Any

import pytest
import requests
from fastmcp import Client
from scion_sdk.connector import build_server

from tests.gitlab_replies import BASE, FakeResponse

PROVIDER = "oidc"
EXTERN_UID = "uid-person-one"
EMAIL = "person-one@example.test"
USERNAME = "person-one"
AMBIGUOUS_EMAIL = "person-two@example.test"
APPROVAL = {"arbora/approval_ref": "owner-1"}
APPROVAL_REF = "owner-1"


class LifecycleGitlab:
    """Routes (verb, url) to canned replies and records every request.

    A route value may be a callable taking the request kwargs, so one URL can
    answer different queries. Replies are (status, body) tuples or plain bodies.
    """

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
            self.calls.append((verb, url, kwargs.get("params"), kwargs.get("json")))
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


def _data(result) -> dict:
    assert not result.is_error, result
    return json.loads(result.content[0].text)["data"]


async def _server(monkeypatch):
    _, mcp = build_server("gitlab_api", command_args=[])
    return mcp


# spec: CONN-GITLAB-API-R009.1
@pytest.mark.spec("CONN-GITLAB-API-R009.1")
async def test_find_user_matches_exactly_and_refuses_ambiguity(monkeypatch):
    person_two = {
        "id": 6,
        "username": "person-two",
        "email": AMBIGUOUS_EMAIL,
        "state": "active",
        "is_admin": False,
        "external": True,
        "identities": [],
    }
    person_three = {
        "id": 8,
        "username": "person-three",
        "email": AMBIGUOUS_EMAIL,
        "state": "blocked",
        "is_admin": False,
        "external": False,
        "identities": [],
    }
    person_one = {
        "id": 5,
        "username": USERNAME,
        "email": EMAIL,
        "state": "active",
        "is_admin": False,
        "external": False,
        "identities": [{"provider": PROVIDER, "extern_uid": EXTERN_UID}],
    }

    def users(**kwargs):
        search = (kwargs.get("params") or {}).get("search")
        if search == EMAIL:
            return [person_one]
        if search == "person":
            # A fragment answer: the exact filter must drop it.
            return [person_one]
        if search == AMBIGUOUS_EMAIL:
            return [person_two, person_three]
        return []

    fake = LifecycleGitlab(
        monkeypatch,
        {
            ("GET", f"{BASE}/projects"): [{"id": 1, "name": "test"}],
            ("GET", f"{BASE}/users"): users,
        },
    )
    mcp = await _server(monkeypatch)
    async with Client(mcp) as client:
        result = await _call(client, "gitlab_find_user", {"email": EMAIL})
        data = _data(result)
        assert data["found"] is True
        assert data["id"] == 5
        assert data["username"] == "person-one"
        assert data["state"] == "active"
        assert data["is_admin"] is False
        assert data["is_external"] is False
        assert data["identities"][0]["provider"] == PROVIDER
        assert data["identities"][0]["extern_uid"] == EXTERN_UID
        assert "email" not in data
        assert "password" not in data

        fragment = await _call(client, "gitlab_find_user", {"email": "person"})
        assert _data(fragment)["found"] is False

        ambiguous = await _call(client, "gitlab_find_user", {"email": AMBIGUOUS_EMAIL})
        assert ambiguous.is_error
        assert "USER_LOOKUP_AMBIGUOUS" in str(ambiguous.content)

        no_key = await _call(client, "gitlab_find_user", {})
        assert no_key.is_error
        assert "INVALID_INPUT" in str(no_key.content)

        two_keys = await _call(
            client,
            "gitlab_find_user",
            {"email": EMAIL, "username": USERNAME},
        )
        assert two_keys.is_error
        assert "INVALID_INPUT" in str(two_keys.content)

    identity_lookup = [
        call for call in fake.calls if (call[2] or {}).get("provider") == PROVIDER
    ]
    assert identity_lookup == []
    # A fragment search never leaves the connector as an exact answer.
    searches = [call[2].get("search") for call in fake.calls if call[2]]
    assert "person" in searches


# spec: CONN-GITLAB-API-R009.2
@pytest.mark.spec("CONN-GITLAB-API-R009.2")
async def test_ensure_federated_user_creates_linked_without_password_and_repeats(
    monkeypatch,
):
    accounts: list[dict[str, Any]] = []

    def users_get(**kwargs):
        params = kwargs.get("params") or {}
        if params.get("provider") == PROVIDER and params.get("extern_uid"):
            return [
                account
                for account in accounts
                if any(
                    identity["extern_uid"] == params["extern_uid"]
                    for identity in account.get("identities") or []
                )
            ]
        if params.get("search") == EMAIL:
            return [account for account in accounts if account["email"] == EMAIL]
        return []

    def users_post(**kwargs):
        body = kwargs.get("json") or {}
        created = {
            **body,
            "id": 5,
            "state": "active",
            "is_admin": False,
            "external": body.get("external", False),
            "identities": [
                {"provider": body["provider"], "extern_uid": body["extern_uid"]}
            ],
        }
        accounts.append(created)
        return created

    def user_link_post(**kwargs):
        accounts[0]["identities"] = [{"provider": PROVIDER, "extern_uid": EXTERN_UID}]
        return accounts[0]

    fake = LifecycleGitlab(
        monkeypatch,
        {
            ("GET", f"{BASE}/projects"): [{"id": 1, "name": "test"}],
            ("GET", f"{BASE}/users"): users_get,
            ("POST", f"{BASE}/users"): users_post,
            ("POST", f"{BASE}/users/7"): user_link_post,
        },
    )
    mcp = await _server(monkeypatch)
    async with Client(mcp) as client:
        args = {
            "username": USERNAME,
            "email": EMAIL,
            "name": "Person One",
            "provider": PROVIDER,
            "extern_uid": EXTERN_UID,
        }
        created = await _call(client, "gitlab_ensure_federated_user", args, write=True)
        data = _data(created)
        assert data["result"] == "created"
        assert data["user_id"] == 5
        create_writes = [c for c in fake.writes() if c[1] == f"{BASE}/users"]
        assert len(create_writes) == 1
        payload = create_writes[0][3]
        assert payload["provider"] == PROVIDER
        assert payload["extern_uid"] == EXTERN_UID
        assert payload["skip_confirmation"] is True
        assert payload["force_random_password"] is True
        assert "password" not in payload
        assert "admin" not in payload

        repeat = await _call(client, "gitlab_ensure_federated_user", args, write=True)
        assert _data(repeat)["result"] == "unchanged"
        assert len(fake.writes()) == 1

        with_password = await _call(
            client,
            "gitlab_ensure_federated_user",
            {**args, "params_json": json.dumps({"password": "secret"})},
            write=True,
        )
        assert with_password.is_error
        assert "PASSWORD_NOT_ALLOWED" in str(with_password.content)
        assert len(fake.writes()) == 1

        as_admin = await _call(
            client,
            "gitlab_ensure_federated_user",
            {**args, "params_json": json.dumps({"admin": True})},
            write=True,
        )
        assert as_admin.is_error
        assert "ADMIN_NOT_ALLOWED" in str(as_admin.content)
        assert len(fake.writes()) == 1

        missing = await _call(
            client, "gitlab_ensure_federated_user", {"username": USERNAME}, write=True
        )
        assert missing.is_error
        assert "INVALID_INPUT" in str(missing.content)

    # An existing account with the e-mail and no link: refused, then linked
    # only when the caller sets link_existing.
    accounts.clear()
    accounts.append(
        {
            "id": 7,
            "username": "person-two",
            "email": EMAIL,
            "state": "active",
            "is_admin": False,
            "external": False,
            "identities": [],
        }
    )
    fake.calls.clear()
    async with Client(mcp) as client:
        args = {
            "username": USERNAME,
            "email": EMAIL,
            "name": "Person One",
            "provider": PROVIDER,
            "extern_uid": EXTERN_UID,
        }
        unlinkable = await _call(
            client, "gitlab_ensure_federated_user", args, write=True
        )
        assert unlinkable.is_error
        assert "USER_EXISTS_UNLINKED" in str(unlinkable.content)
        assert fake.writes() == []

        linked = await _call(
            client,
            "gitlab_ensure_federated_user",
            {**args, "link_existing": True},
            write=True,
        )
        assert _data(linked)["result"] == "linked"
        assert _data(linked)["user_id"] == 7
        link_writes = [c for c in fake.writes() if c[0] == "POST"]
        assert len(link_writes) == 1
        assert link_writes[0][1] == f"{BASE}/users/7"

        after_link = await _call(
            client, "gitlab_ensure_federated_user", args, write=True
        )
        assert _data(after_link)["result"] == "unchanged"
        assert len(fake.writes()) == 1


# spec: CONN-GITLAB-API-R009.3
@pytest.mark.spec("CONN-GITLAB-API-R009.3")
async def test_set_user_state_is_idempotent_and_never_blocks_an_administrator(
    monkeypatch,
):
    users = {
        5: {"id": 5, "username": "person-one", "state": "blocked", "is_admin": False},
        6: {"id": 6, "username": "person-admin", "state": "active", "is_admin": True},
        7: {"id": 7, "username": "person-three", "state": "active", "is_admin": False},
    }

    def user_read(**kwargs):
        url = kwargs.get("url") or ""
        user_id = int(url.rsplit("/", 1)[-1])
        if user_id not in users:
            return (404, {"message": "404 Not found"})
        return users[user_id]

    fake = LifecycleGitlab(
        monkeypatch,
        {
            ("GET", f"{BASE}/projects"): [{"id": 1, "name": "test"}],
            ("GET", f"{BASE}/users/5"): user_read,
            ("GET", f"{BASE}/users/6"): user_read,
            ("GET", f"{BASE}/users/7"): user_read,
            ("GET", f"{BASE}/users/8"): user_read,
            ("GET", f"{BASE}/user"): {"id": 99, "username": "the-operator"},
            ("POST", f"{BASE}/users/7/block"): {},
        },
    )
    mcp = await _server(monkeypatch)
    async with Client(mcp) as client:
        blocked = await _call(
            client,
            "gitlab_set_user_state",
            {"user_id": 5, "state": "blocked"},
            write=True,
        )
        data = _data(blocked)
        assert data["result"] == "unchanged"
        assert data["previous_state"] == "blocked"
        assert data["state"] == "blocked"
        assert fake.writes() == []

        admin = await _call(
            client,
            "gitlab_set_user_state",
            {"user_id": 6, "state": "blocked"},
            write=True,
        )
        assert admin.is_error
        assert "ADMIN_STATE_REFUSED" in str(admin.content)
        assert fake.writes() == []

        changed = await _call(
            client,
            "gitlab_set_user_state",
            {"user_id": 7, "state": "blocked"},
            write=True,
        )
        data = _data(changed)
        assert data["result"] == "changed"
        assert data["previous_state"] == "active"
        assert data["state"] == "blocked"
        block_writes = [c for c in fake.writes() if c[0] == "POST"]
        assert len(block_writes) == 1
        assert block_writes[0][1] == f"{BASE}/users/7/block"

        missing = await _call(
            client,
            "gitlab_set_user_state",
            {"user_id": 8, "state": "blocked"},
            write=True,
        )
        assert missing.is_error
        assert "USER_NOT_FOUND" in str(missing.content)
        assert len(fake.writes()) == 1

        unknown = await _call(
            client,
            "gitlab_set_user_state",
            {"user_id": 5, "state": "sideways"},
            write=True,
        )
        assert unknown.is_error
        assert "INVALID_INPUT" in str(unknown.content)
        assert len(fake.writes()) == 1


# spec: CONN-GITLAB-API-R009.4
@pytest.mark.spec("CONN-GITLAB-API-R009.4")
async def test_set_member_is_idempotent_and_refuses_management_levels(
    monkeypatch,
):
    members: dict[tuple[int, int], int] = {}
    scopes = {9, 11}

    def user_read(**kwargs):
        url = kwargs.get("url") or ""
        user_id = int(url.rsplit("/", 1)[-1])
        if user_id != 5:
            return (404, {"message": "404 Not found"})
        return {"id": 5, "username": USERNAME}

    def member_read(**kwargs):
        url = kwargs.get("url") or ""
        match = re.search(r"/(groups|projects)/(\d+)/members/(\d+)$", url)
        scope_id, user_id = int(match.group(2)), int(match.group(3))
        if scope_id not in scopes or (scope_id, user_id) not in members:
            return (404, {"message": "404 Not found"})
        return {"id": user_id, "access_level": members[(scope_id, user_id)]}

    def member_write(**kwargs):
        url = kwargs.get("url") or ""
        body = kwargs.get("json") or {}
        match = re.search(r"/(groups|projects)/(\d+)/members", url)
        scope_id = int(match.group(2))
        if scope_id not in scopes:
            return (404, {"message": "404 Not found"})
        if body.get("user_id") is not None:
            user_id = int(body["user_id"])
        else:
            user_id = int(url.rstrip("/").rsplit("/", 1)[-1])
        members[(scope_id, user_id)] = int(body["access_level"])
        return {"id": user_id, "access_level": body["access_level"]}

    def member_delete(**kwargs):
        url = kwargs.get("url") or ""
        match = re.search(r"/(groups|projects)/(\d+)/members/(\d+)$", url)
        scope_id, user_id = int(match.group(2)), int(match.group(3))
        members.pop((scope_id, user_id), None)
        return {}

    fake = LifecycleGitlab(
        monkeypatch,
        {
            ("GET", f"{BASE}/projects"): [{"id": 1, "name": "test"}],
            ("GET", f"{BASE}/users/5"): user_read,
            ("GET", f"{BASE}/users/77"): user_read,
            ("GET", f"{BASE}/groups/9/members/5"): member_read,
            ("GET", f"{BASE}/groups/99/members/5"): member_read,
            ("GET", f"{BASE}/projects/11/members/5"): member_read,
            ("POST", f"{BASE}/groups/9/members"): member_write,
            ("POST", f"{BASE}/groups/99/members"): member_write,
            ("PUT", f"{BASE}/groups/9/members/5"): member_write,
            ("PUT", f"{BASE}/projects/11/members/5"): member_write,
            ("DELETE", f"{BASE}/groups/9/members/5"): member_delete,
            ("DELETE", f"{BASE}/projects/11/members/5"): member_delete,
        },
    )
    mcp = await _server(monkeypatch)
    async with Client(mcp) as client:
        added = await _call(
            client,
            "gitlab_set_member",
            {"scope": "group", "scope_id": 9, "user_id": 5, "access_level": "reporter"},
            write=True,
        )
        assert _data(added)["result"] == "changed"
        assert _data(added)["access_level"] == 20
        again = await _call(
            client,
            "gitlab_set_member",
            {"scope": "group", "scope_id": 9, "user_id": 5, "access_level": "reporter"},
            write=True,
        )
        assert _data(again)["result"] == "unchanged"
        add_writes = [c for c in fake.writes() if c[0] == "POST"]
        assert len(add_writes) == 1

        owner = await _call(
            client,
            "gitlab_set_member",
            {"scope": "group", "scope_id": 9, "user_id": 5, "access_level": "owner"},
            write=True,
        )
        assert owner.is_error
        assert "ACCESS_LEVEL_NOT_ALLOWED" in str(owner.content)
        maintainer = await _call(
            client,
            "gitlab_set_member",
            {
                "scope": "group",
                "scope_id": 9,
                "user_id": 5,
                "access_level": "maintainer",
            },
            write=True,
        )
        assert maintainer.is_error
        assert "ACCESS_LEVEL_NOT_ALLOWED" in str(maintainer.content)
        assert len(fake.writes()) == 1

        removed = await _call(
            client,
            "gitlab_set_member",
            {"scope": "group", "scope_id": 9, "user_id": 5, "access_level": "none"},
            write=True,
        )
        assert _data(removed)["result"] == "changed"
        second_none = await _call(
            client,
            "gitlab_set_member",
            {"scope": "group", "scope_id": 9, "user_id": 5, "access_level": "none"},
            write=True,
        )
        assert _data(second_none)["result"] == "unchanged"
        delete_writes = [c for c in fake.writes() if c[0] == "DELETE"]
        assert len(delete_writes) == 1

        no_scope = await _call(
            client,
            "gitlab_set_member",
            {
                "scope": "group",
                "scope_id": 99,
                "user_id": 5,
                "access_level": "developer",
            },
            write=True,
        )
        assert no_scope.is_error
        assert "MEMBER_SCOPE_NOT_FOUND" in str(no_scope.content)

        bad_scope = await _call(
            client,
            "gitlab_set_member",
            {"scope": "tenant", "scope_id": 9, "user_id": 5, "access_level": "guest"},
            write=True,
        )
        assert bad_scope.is_error
        assert "INVALID_INPUT" in str(bad_scope.content)

        bad_user = await _call(
            client,
            "gitlab_set_member",
            {
                "scope": "project",
                "scope_id": 11,
                "user_id": 77,
                "access_level": "guest",
            },
            write=True,
        )
        assert bad_user.is_error
        assert "USER_NOT_FOUND" in str(bad_user.content)
