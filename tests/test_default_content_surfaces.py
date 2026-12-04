"""CONN-GITLAB-API-CONNECTOR-CONTENT-R001: packaged content is served by default."""

import asyncio
import tomllib
from pathlib import Path

import pytest
from fastmcp import Client
from scion_sdk.connector import build_server

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.spec("CONN-GITLAB-API-CONNECTOR-CONTENT-R001")
def test_default_content_surfaces():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    entries = project["entry-points"]["scion_sdk.connector"]
    assert entries == {"gitlab-mcp": "gitlab_api:connector"}
    prompts = {p.stem for p in (ROOT / "gitlab_api/prompts").glob("*.json")}

    async def listed():
        _, mcp = build_server("gitlab_api", command_args=[])
        async with Client(mcp) as client:
            resources = {str(r.uri) for r in await client.list_resources()}
            names = {p.name for p in await client.list_prompts()}
            return resources, names

    resources, names = asyncio.run(listed())
    assert any(r.startswith("skill://") for r in resources)
    assert any(r.startswith("ontology://") for r in resources)
    assert prompts and {p.replace("-", "_") for p in prompts} <= {
        n.replace("-", "_") for n in names
    }
