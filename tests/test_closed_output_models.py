"""R010.3: the two instance configuration reads serve closed named models.

The read tools ``gitlab_instances_list`` and ``gitlab_instances_get``
answer the fixed-field pydantic models ``GitlabInstanceListView`` and
``GitlabInstanceView``, built by allowlist picks out of the instance
registry: a new registry field never enters the served payload, and no
field is named secret, token, password, key or credential — the
credential presence is served as the ``auth_configured`` boolean. An
unknown or unconfigured instance answers a raised refusal, not a
free-form envelope.
"""

from __future__ import annotations

import json
import secrets

from fastmcp import Client
from scion_sdk.connector import build_server

from gitlab_api import instances
from gitlab_api.tool_effects import (
    GitlabInstanceListView,
    GitlabInstanceView,
    instance_view,
)

PACKAGE = "gitlab_api"

#: The fixed fields of the two closed models: the instance view carries
#: the configuration facts a caller needs — which tenant, where it lives,
#: whether a TLS profile and an auth credential are configured — and the
#: list view carries the views.
VIEW_FIELDS = {"name", "url", "tls_profile_configured", "auth_configured"}
LIST_FIELDS = {"count", "instances"}

#: No field of a configuration read is named after a credential.
CREDENTIAL_WORDS = ("secret", "token", "password", "key", "credential")


def _patch_config(monkeypatch, gitlab_instances):
    """Point the registry at a fake scion-sdk config singleton."""
    monkeypatch.setattr(
        instances,
        "setting",
        lambda key, default=None, cast=None: gitlab_instances,
    )


# spec: CONN-GITLAB-API-R010.3
async def test_the_instance_reads_serve_closed_models_that_drop_new_fields(
    monkeypatch,
):
    # The models carry exactly their fixed fields, no others.
    assert set(GitlabInstanceView.model_fields) == VIEW_FIELDS
    assert set(GitlabInstanceListView.model_fields) == LIST_FIELDS
    # No field is named secret, token, password, key or credential.
    for model in (GitlabInstanceView, GitlabInstanceListView):
        for field in model.model_fields:
            assert not any(word in field for word in CREDENTIAL_WORDS), field
    # A fake upstream payload with extra secret-like fields — minted at
    # run time, never a literal — is dropped by the allowlist pick.
    minted = [secrets.token_hex(16) for _ in range(3)]
    payload = {
        "name": "prod",
        "url": "https://gl.acme.io",
        "tls_profile_configured": True,
        "auth_configured": True,
        "api_token": minted[0],
        "client_secret": minted[1],
        "password": minted[2],
    }
    dumped = instance_view(payload).model_dump()
    assert set(dumped) == VIEW_FIELDS
    rendered = json.dumps(dumped)
    for value in minted:
        assert value not in rendered

    # The served output schemas are closed on the fixed fields.
    _patch_config(
        monkeypatch,
        [
            {
                "name": "prod",
                "url": "https://gl.acme.io",
                "token": secrets.token_hex(16),
                "tls_profile": "private-pki",
            }
        ],
    )
    _, mcp = build_server(PACKAGE, command_args=[])
    tools = {t.name: t for t in await mcp.list_tools()}
    for name, fields in (
        ("gitlab_instances_list", LIST_FIELDS),
        ("gitlab_instances_get", VIEW_FIELDS),
    ):
        schema = tools[name].output_schema or {}
        assert set(schema.get("properties", {})) == fields, name
        assert schema.get("additionalProperties") is not True, name

    # The served payloads answer exactly the model's fixed fields, and an
    # unknown instance answers a raised refusal.
    async with Client(mcp) as client:
        listed = await client.call_tool(
            "gitlab_instances_list", {}, raise_on_error=False
        )
        assert not listed.is_error, listed
        assert json.loads(listed.content[0].text) == {
            "count": 1,
            "instances": [
                {
                    "name": "prod",
                    "url": "https://gl.acme.io",
                    "tls_profile_configured": True,
                    "auth_configured": True,
                }
            ],
        }
        one = await client.call_tool(
            "gitlab_instances_get", {"name": "prod"}, raise_on_error=False
        )
        assert not one.is_error, one
        assert json.loads(one.content[0].text) == {
            "name": "prod",
            "url": "https://gl.acme.io",
            "tls_profile_configured": True,
            "auth_configured": True,
        }
        ghost = await client.call_tool(
            "gitlab_instances_get", {"name": "ghost"}, raise_on_error=False
        )
        assert ghost.is_error
        assert "not configured" in str(ghost.content)
