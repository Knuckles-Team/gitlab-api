"""Hot-path proof: the find-user lookup never misses a user who exists.

The children of CONN-GITLAB-API-R009.1: the username lookup asks GitLab by
the exact ``username=`` parameter, the e-mail lookup pages every ``search``
result to the end, a lookup that outgrows the hard cap refuses
``USER_LOOKUP_TOO_BROAD`` instead of truncating, and the identity-link
lookup pages past the first two results. Mocked HTTP only: a fake upstream
answers ``GET /users`` page by page with GitLab's pagination headers and
records every request, so the tests prove which request the lookup sent and
what it answered without reaching a live service.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
import requests
from fastmcp import Client
from scion_sdk.connector import build_server

from gitlab_api.api.api_client_users_groups import USER_LOOKUP_MAX_PAGES
from tests.gitlab_replies import BASE, FakeResponse

PROVIDER = "oidc"
EXTERN_UID = "uid-person-one"
EMAIL = "person-one@example.test"
USERNAME = "person-one"


def _user(
    user_id: int,
    username: str,
    email: str,
    identities: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    return {
        "id": user_id,
        "username": username,
        "email": email,
        "state": "active",
        "is_admin": False,
        "external": False,
        "identities": identities or [],
    }


class PagedUsers:
    """A fake upstream that pages ``GET /users`` and records every request.

    ``route`` answers the request params with the users of the page and the
    next page number or ``None``. A page with a next number answers
    GitLab's pagination headers (``x-next-page`` and a ``Link`` with
    ``rel="next"``); the last page of a lookup answers neither. Every reply
    is cut to the ``per_page`` the connector asked for, as the real endpoint
    does, so a page-size shortcut truncates the answer here too.
    """

    def __init__(self, monkeypatch, route):
        self.route = route
        self.lookup_calls: list[dict[str, Any]] = []
        for verb in ("get", "put", "post", "delete"):
            monkeypatch.setattr(
                requests.Session, verb, self._make(verb.upper()), raising=True
            )

    def _make(self, verb: str):
        def handler(session, *args, **kwargs):
            url = kwargs.get("url") or (args[0] if args else "")
            params = dict(kwargs.get("params") or {})
            if verb != "GET" or url != f"{BASE}/users":
                return FakeResponse(200, [{"id": 1, "name": "test"}])
            self.lookup_calls.append({"verb": verb, "url": url, "params": params})
            users, next_page = self.route(params)
            per_page = int(params.get("per_page") or 20)
            response = FakeResponse(200, users[:per_page])
            if next_page is not None:
                response.headers["x-next-page"] = str(next_page)
                response.headers["Link"] = (
                    f'<{BASE}/users?page={next_page}&per_page={per_page}>; rel="next"'
                )
            return response

        return handler


async def _server(monkeypatch):
    _, mcp = build_server("gitlab_api", command_args=[])
    return mcp


def _data(result) -> dict:
    assert not result.is_error, result
    return json.loads(result.content[0].text)["data"]


# spec: CONN-GITLAB-API-R009.1.1
@pytest.mark.spec("CONN-GITLAB-API-R009.1.1")
async def test_username_lookup_sends_the_exact_param_and_finds_the_last_hit(
    monkeypatch,
):
    # The bug this row closes: a fuzzy search for a short username answered
    # other users and the tool said found: false for a user who exists. The
    # fake answers the fuzzy search with the two hits that hid the account
    # and the exact username lookup with a page of more than two users whose
    # exact match is LAST.
    def route(params):
        if params.get("username") == USERNAME:
            return (
                [
                    _user(31, "al", "al-one@example.test"),
                    _user(32, "al2", "al-two@example.test"),
                    _user(5, USERNAME, EMAIL),
                ],
                None,
            )
        if params.get("search") == USERNAME:
            return (
                [
                    _user(31, "al", "al-one@example.test"),
                    _user(32, "al2", "al-two@example.test"),
                ],
                None,
            )
        return ([], None)

    fake = PagedUsers(monkeypatch, route)
    mcp = await _server(monkeypatch)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "gitlab_find_user", {"username": USERNAME}, raise_on_error=False
        )
        data = _data(result)
        assert data["found"] is True
        assert data["id"] == 5
        assert data["username"] == USERNAME

    assert len(fake.lookup_calls) == 1
    request = fake.lookup_calls[0]["params"]
    assert request.get("username") == USERNAME
    assert "search" not in request
    assert request.get("per_page") == 100


# spec: CONN-GITLAB-API-R009.1.2
@pytest.mark.spec("CONN-GITLAB-API-R009.1.2")
async def test_email_lookup_pages_to_the_end_and_finds_the_last_page(monkeypatch):
    # The page numbers are not sequential on purpose: page 1 answers the
    # x-next-page header with 7 and page 7 answers only the Link header
    # pointing at 9, so a lookup that incremented the pages (2, 3, ...) or
    # ignored the headers misses the exact match on the last page.
    def route(params):
        assert params.get("search") == EMAIL
        page = int(params.get("page") or 1)
        if page == 1:
            return (
                [
                    _user(41, "early-one", "early-one@example.test"),
                    _user(42, "early-two", "early-two@example.test"),
                    _user(43, "early-three", "early-three@example.test"),
                ],
                7,
            )
        if page == 7:
            return (
                [
                    _user(44, "middle-one", "middle-one@example.test"),
                    _user(45, "middle-two", "middle-two@example.test"),
                ],
                9,
            )
        if page == 9:
            return ([_user(5, USERNAME, EMAIL)], None)
        return ([], None)

    fake = PagedUsers(monkeypatch, route)
    mcp = await _server(monkeypatch)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "gitlab_find_user", {"email": EMAIL}, raise_on_error=False
        )
        data = _data(result)
        assert data["found"] is True
        assert data["id"] == 5
        assert data["username"] == USERNAME

    pages = [call["params"].get("page") for call in fake.lookup_calls]
    assert pages == [None, 7, 9]
    assert all(
        call["params"].get("per_page") == 100 for call in fake.lookup_calls
    )


# spec: CONN-GITLAB-API-R009.1.3
@pytest.mark.spec("CONN-GITLAB-API-R009.1.3")
async def test_too_broad_lookup_refuses_instead_of_truncating(monkeypatch):
    # The fake holds a full page of users behind every page and answers a
    # next page on all of them: the lookup outgrows the hard cap and must
    # refuse, never answer a truncated set or a partial result.
    def route(params):
        page = int(params.get("page") or 1)
        users = [
            _user(
                page * 1000 + n,
                f"user-{page}-{n}",
                f"user-{page}-{n}@example.test",
            )
            for n in range(100)
        ]
        return users, page + 1

    fake = PagedUsers(monkeypatch, route)
    mcp = await _server(monkeypatch)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "gitlab_find_user", {"email": EMAIL}, raise_on_error=False
        )
        assert result.is_error
        assert "USER_LOOKUP_TOO_BROAD" in str(result.content)
        assert "found" not in str(result.content)

    assert len(fake.lookup_calls) == USER_LOOKUP_MAX_PAGES
    assert all(
        call["params"].get("per_page") == 100 for call in fake.lookup_calls
    )


# spec: CONN-GITLAB-API-R009.1.4
@pytest.mark.spec("CONN-GITLAB-API-R009.1.4")
async def test_identity_lookup_pages_past_the_first_two_results(monkeypatch):
    # The old lookup asked for two results at most and the link match sat
    # outside them: the fake answers the first page with more than two users
    # carrying other identity links and the match on page 5, so a lookup
    # that trusts a two-result page answers found: false for a user who
    # exists.
    def route(params):
        if params.get("provider") != PROVIDER or params.get("extern_uid") != EXTERN_UID:
            return ([], None)
        page = int(params.get("page") or 1)
        if page == 1:
            return (
                [
                    _user(
                        61,
                        "other-one",
                        "other-one@example.test",
                        [{"provider": PROVIDER, "extern_uid": "uid-other-one"}],
                    ),
                    _user(
                        62,
                        "other-two",
                        "other-two@example.test",
                        [{"provider": PROVIDER, "extern_uid": "uid-other-two"}],
                    ),
                    _user(
                        63,
                        "other-three",
                        "other-three@example.test",
                        [{"provider": PROVIDER, "extern_uid": "uid-other-three"}],
                    ),
                ],
                5,
            )
        if page == 5:
            return (
                [
                    _user(
                        5,
                        USERNAME,
                        EMAIL,
                        [{"provider": PROVIDER, "extern_uid": EXTERN_UID}],
                    )
                ],
                None,
            )
        return ([], None)

    fake = PagedUsers(monkeypatch, route)
    mcp = await _server(monkeypatch)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "gitlab_find_user",
            {"provider": PROVIDER, "extern_uid": EXTERN_UID},
            raise_on_error=False,
        )
        data = _data(result)
        assert data["found"] is True
        assert data["id"] == 5
        assert data["identities"][0]["extern_uid"] == EXTERN_UID

    pages = [call["params"].get("page") for call in fake.lookup_calls]
    assert pages == [None, 5]
    assert all(
        call["params"].get("provider") == PROVIDER for call in fake.lookup_calls
    )
    assert all(
        call["params"].get("extern_uid") == EXTERN_UID for call in fake.lookup_calls
    )
    assert all(
        call["params"].get("per_page") == 100 for call in fake.lookup_calls
    )
