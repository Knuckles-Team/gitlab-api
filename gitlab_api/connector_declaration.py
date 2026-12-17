"""What GitLab provides to the core (SCION-CONNECTOR-CONTROL-R075.9).

Declared in typed code; the served ``connector://resources`` is derived from it.
"""

from __future__ import annotations

from scion_sdk.manifest.connector_declaration import (
    CapabilityClaim,
    ConnectorDeclaration,
    DashboardCard,
)

DECLARATION = ConnectorDeclaration(
    title="GitLab",
    capabilities=(
        CapabilityClaim(id="git", tool="gitlab_get_branch"),
        CapabilityClaim(id="ci", tool="gitlab_get_pipeline"),
    ),
    dashboard=DashboardCard(widget_type="gitlab", name="GitLab", category="DevOps", icon="gitlab", env_prefix="GITLAB"),
)
