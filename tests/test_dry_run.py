"""A dry run changes nothing, and only the tools that can do one offer it."""

from __future__ import annotations

import json
import secrets
from typing import Any

import pytest
import requests
from fastmcp import Client
from scion_sdk.connector import build_server
from scion_sdk.exceptions import ParameterError
from scion_sdk.mcp.call_context import APPROVAL_META_KEY

from gitlab_api.api_client import Api

COMMIT = {"project_id": 7, "commit_hash": "abc123", "branch": "main"}

#: The served tools that offer a dry run, each with the arguments of a call, the
#: request it sends and where the value travels. The GitLab API documents
#: ``dry_run`` for exactly these endpoints (commits: cherry-pick and revert;
#: environments: delete multiple stopped review apps).
DOCUMENTED: dict[str, tuple[dict[str, Any], str, str, str]] = {
    "gitlab_cherry_pick_commit": (
        COMMIT | {"message": "picked"},
        "POST",
        "/projects/7/repository/commits/abc123/cherry_pick",
        "json",
    ),
    "gitlab_revert_commit": (
        COMMIT,
        "POST",
        "/projects/7/repository/commits/abc123/revert",
        "json",
    ),
    "gitlab_delete_stopped_environments": (
        {"project_id": 7},
        "DELETE",
        "/projects/7/environments/review_apps",
        "params",
    ),
}


class Recorder:
    """GitLab as its documentation describes a dry run, with every request kept."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, *, confirms: bool = True):
        self.confirms = confirms
        self.requests: list[tuple[str, str, dict[str, Any]]] = []
        for verb in ("get", "post", "put", "patch", "delete"):
            monkeypatch.setattr(requests.Session, verb, self._send(verb.upper()))

    @property
    def writes(self) -> list[tuple[str, str, dict[str, Any]]]:
        return [request for request in self.requests if request[0] != "GET"]

    def _send(self, verb: str):
        def send(session: Any, *args: Any, **kwargs: Any) -> requests.Response:
            url = kwargs.get("url") or args[0]
            sent = {k: kwargs.get(k) or {} for k in ("json", "params")}
            self.requests.append((verb, url, sent))
            answer = requests.Response()
            answer.status_code = 200
            answer._content = json.dumps(self._answer(url, sent)).encode()
            return answer

        return send

    def _answer(self, url: str, sent: dict[str, Any]) -> dict[str, Any]:
        if url.endswith("/review_apps"):
            return {
                "scheduled_entries": [{"id": 387, "name": "review/one"}],
                "unprocessable_entries": [],
            }
        if self.confirms and sent["json"].get("dry_run"):
            return {"dry_run": "success"}
        return {"id": "def456", "title": "picked"}


async def _call(tool: str, arguments: dict[str, Any], **options: Any) -> Any:
    _, mcp = build_server("gitlab_api", command_args=[])
    async with Client(mcp) as client:
        return await client.call_tool(
            tool, arguments, meta={APPROVAL_META_KEY: "test"}, **options
        )


def _data(result: Any) -> dict[str, Any]:
    return json.loads(result.content[0].text)["data"]


# spec: CONN-GITLAB-API-R011
@pytest.mark.spec("CONN-GITLAB-API-R011")
async def test_only_documented_endpoints_offer_a_dry_run(monkeypatch):
    recorder = Recorder(monkeypatch)
    _, mcp = build_server("gitlab_api", command_args=[])
    async with Client(mcp) as client:
        served = {tool.name: tool for tool in await client.list_tools()}
        offering = {
            name
            for name, tool in served.items()
            if {"dry_run", "dryRun"} & set(tool.input_schema["properties"])
        }
        assert offering == set(DOCUMENTED)
        assert len(served) > 200
        for name in sorted(set(served) - offering):
            for spelling in ("dry_run", "dryRun"):
                with pytest.raises(Exception, match=spelling):
                    await client.call_tool(
                        name, {spelling: True}, meta={APPROVAL_META_KEY: "test"}
                    )
    assert recorder.requests == []


# spec: CONN-GITLAB-API-R011
@pytest.mark.spec("CONN-GITLAB-API-R011")
@pytest.mark.parametrize("tool", sorted(DOCUMENTED))
@pytest.mark.parametrize("dry_run", [True, False])
async def test_the_request_always_carries_the_value(monkeypatch, tool, dry_run):
    recorder = Recorder(monkeypatch)
    arguments, verb, path, place = DOCUMENTED[tool]
    await _call(tool, arguments | {"dry_run": dry_run, "confirm": True})
    [(sent_verb, url, sent)] = recorder.writes
    assert (sent_verb, url.partition("/api/v4")[2]) == (verb, path)
    expected = str(dry_run).lower() if place == "params" else dry_run
    assert sent[place]["dry_run"] == expected


# spec: CONN-GITLAB-API-R011
@pytest.mark.spec("CONN-GITLAB-API-R011")
@pytest.mark.parametrize("tool", ["gitlab_cherry_pick_commit", "gitlab_revert_commit"])
async def test_a_commit_dry_run_says_nothing_was_committed(monkeypatch, tool):
    Recorder(monkeypatch)
    data = _data(await _call(tool, COMMIT | {"dry_run": True}))
    assert (data["dry_run"], data["committed"]) == (True, False)
    assert "Nothing was committed" in data["message"]
    made = _data(await _call(tool, COMMIT | {"confirm": True}))
    assert made["id"] == "def456"


def _takes_a_map(schema: dict[str, Any]) -> bool:
    return '"object"' in json.dumps(schema)


def _bodies(name: str, schema: dict[str, Any]) -> list[Any]:
    """Free bodies that hold a dry-run key, in the shape ``name`` takes."""
    if name == "params_json":
        return ['{"dry_run": true}', '{"data": {"dryRun": false}}']
    inner = [{key: value} for key in ("dry_run", "dryRun") for value in (True, False)]
    inner += [{"dry_run": "true"}, {"options": {"dry_run": None}}]
    if '"array"' in json.dumps(schema):
        return [[item] for item in inner]
    return [*inner, json.dumps(inner[0])]


# spec: CONN-GITLAB-API-R011
@pytest.mark.spec("CONN-GITLAB-API-R011")
async def test_a_dry_run_in_a_free_body_is_refused_by_every_tool(monkeypatch):
    recorder = Recorder(monkeypatch)
    _, mcp = build_server("gitlab_api", command_args=[])
    checked: set[tuple[str, str]] = set()
    async with Client(mcp) as client:
        for tool in await client.list_tools():
            for name, schema in tool.input_schema["properties"].items():
                free = name == "params_json" or _takes_a_map(schema)
                if not free or name in {"variables", "job_variable_attributes"}:
                    continue
                advice = "Pass the dry_run" if tool.name in DOCUMENTED else "no dry run"
                for body in _bodies(name, schema):
                    with pytest.raises(Exception, match=f"MISPLACED.*{advice}"):
                        await client.call_tool(
                            tool.name,
                            {name: body, "confirm": True},
                            meta={APPROVAL_META_KEY: "test"},
                        )
                checked.add((tool.name, name))
    assert len({tool for tool, name in checked if name == "data"}) > 100
    assert ("gitlab_api_request", "json") in checked
    assert recorder.requests == []


# spec: CONN-GITLAB-API-R011
@pytest.mark.spec("CONN-GITLAB-API-R011")
def test_the_client_refuses_a_dry_run_in_the_body(monkeypatch):
    recorder = Recorder(monkeypatch)
    api = Api(url="https://gitlab.example.org", token=secrets.token_hex())
    recorder.requests.clear()
    for change in (api.cherry_pick_commit, api.revert_commit):
        with pytest.raises(ParameterError, match="MISPLACED"):
            change(**COMMIT, data={"branch": "main", "dry_run": True})
    assert recorder.writes == []


# spec: CONN-GITLAB-API-R011
@pytest.mark.spec("CONN-GITLAB-API-R011")
async def test_a_caller_may_name_a_variable_dry_run(monkeypatch):
    recorder = Recorder(monkeypatch)
    await _call(
        "gitlab_run_pipeline",
        {
            "project_id": 7,
            "ref": "main",
            "variables": {"dry_run": "true"},
            "confirm": True,
        },
        raise_on_error=False,
    )
    assert len(recorder.writes) == 1


# spec: CONN-GITLAB-API-R012
@pytest.mark.spec("CONN-GITLAB-API-R012")
@pytest.mark.parametrize(
    "arguments",
    [
        {"branch": "main", "message": "why", "actions": [{"action": "create"}]},
        {"message": "why", "data": {"branch": "main"}},
        {"message": "x", "data": {"branch": "main", "commit_message": "why"}},
    ],
)
async def test_a_commit_carries_its_message(monkeypatch, arguments):
    recorder = Recorder(monkeypatch)
    await _call(
        "gitlab_create_commit", {"project_id": 7, "confirm": True} | arguments
    )
    body = recorder.writes[0][2]["json"]
    assert (body["branch"], body["commit_message"]) == ("main", "why")
    assert body.get("actions") == arguments.get("actions")


# spec: CONN-GITLAB-API-R011
@pytest.mark.spec("CONN-GITLAB-API-R011")
async def test_an_unconfirmed_dry_run_is_refused(monkeypatch):
    Recorder(monkeypatch, confirms=False)
    result = await _call(
        "gitlab_revert_commit", COMMIT | {"dry_run": True}, raise_on_error=False
    )
    assert result.is_error
    assert "did not confirm the dry run" in result.content[0].text


# spec: CONN-GITLAB-API-R011
@pytest.mark.spec("CONN-GITLAB-API-R011")
async def test_the_environment_deletion_defaults_to_a_dry_run(monkeypatch):
    recorder = Recorder(monkeypatch)
    tool = "gitlab_delete_stopped_environments"
    preview = _data(await _call(tool, {"project_id": 7, "confirm": True}))
    assert recorder.writes[0][2]["params"]["dry_run"] == "true"
    assert (preview["dry_run"], preview["deletion_scheduled"]) == (True, False)
    assert "nothing was deleted" in preview["message"]
    assert preview["scheduled_entries"][0]["name"] == "review/one"
    deleted = _data(
        await _call(tool, {"project_id": 7, "dry_run": False, "confirm": True})
    )
    assert (deleted["dry_run"], deleted["deletion_scheduled"]) == (False, True)
