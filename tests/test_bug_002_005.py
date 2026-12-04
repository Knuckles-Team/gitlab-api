"""Optional inputs stay optional (R005) and every request has a timeout (R007)."""

import asyncio
import types

import pytest
import requests
from pydantic import BaseModel
from scion_sdk.connector import build_server

from gitlab_api import gitlab_input_models as models
from gitlab_api.api import api_client_base


def _required_optional(schema: dict) -> list[str]:
    required = set(schema.get("required") or [])
    bad = []
    for name, prop in (schema.get("properties") or {}).items():
        nullable = any(
            isinstance(option, dict) and option.get("type") == "null"
            for option in prop.get("anyOf", [])
        )
        if nullable and name in required:
            bad.append(name)
    return bad


@pytest.mark.spec("CONN-GITLAB-API-R005")
def test_no_tool_schema_requires_an_optional_field():
    _, mcp = build_server("gitlab_api", command_args=[])
    tools = asyncio.run(mcp.list_tools())
    offenders = {t.name: _required_optional(t.parameters) for t in tools}
    assert {k: v for k, v in offenders.items() if v} == {}
    names = {t.name for t in tools}
    assert "gitlab_get_project_merge_request" in names
    schema = next(t for t in tools if t.name == "gitlab_get_project_merge_request")
    assert "title" not in schema.parameters.get("required", [])


@pytest.mark.spec("CONN-GITLAB-API-R005")
def test_no_input_model_requires_an_optional_field():
    offenders = {}
    for name, value in vars(models).items():
        if (
            isinstance(value, type)
            and issubclass(value, BaseModel)
            and value.__module__ == models.__name__
        ):
            bad = _required_optional(value.model_json_schema())
            if bad:
                offenders[name] = bad
    assert offenders == {}
    assert models.MergeRequestModel().title is None


@pytest.mark.spec("CONN-GITLAB-API-R007")
def test_rest_session_applies_a_default_timeout(monkeypatch):
    seen = {}

    def fake(self, *args, **kwargs):
        seen.update(kwargs)
        return types.SimpleNamespace(status_code=200)

    monkeypatch.delenv("GITLAB_REQUEST_TIMEOUT", raising=False)
    monkeypatch.setattr(requests.Session, "request", fake)
    session = api_client_base._TimeoutSession()
    session.request("GET", "http://gitlab.invalid/x")
    assert seen["timeout"] == api_client_base.DEFAULT_REQUEST_TIMEOUT == 30.0
    session.request("GET", "http://gitlab.invalid/x", timeout=5)
    assert seen["timeout"] == 5
    monkeypatch.setenv("GITLAB_REQUEST_TIMEOUT", "12")
    session.request("GET", "http://gitlab.invalid/x")
    assert seen["timeout"] == 12.0


@pytest.mark.spec("CONN-GITLAB-API-R007")
@pytest.mark.parametrize("bad", ["0", "-3"])
def test_timeout_falls_back_on_bad_value(monkeypatch, bad):
    monkeypatch.setenv("GITLAB_REQUEST_TIMEOUT", bad)
    assert api_client_base.request_timeout() == 30.0
