#!/usr/bin/env python

from scion_sdk.connector import Connector
from scion_sdk.scm import register_scm_normalizer

from gitlab_api.api_client import Api
from gitlab_api.auth import get_client
from gitlab_api.dry_run import register_dry_run_placement
from gitlab_api.scm_events import GitlabEventNormalizer

# Importing the effect module runs the one declaration mechanism (R010):
# every write-verb api method is declared destructive at import time, so
# every generated tool carries its declaration when it registers.
from gitlab_api.tool_effects import register_effect_alignment

#: Operations the SDK refuses to serve unless they declare the owner-approval
#: flag (SCION-SCM-R003.3): the merge-request state changes and the person
#: lifecycle writes that grant, revoke or switch access.
OWNER_APPROVAL_OPERATIONS: tuple[str, ...] = (
    "accept_merge_request",
    "approve_merge_request",
    "close_merge_request",
    "create_merge_request",
    "create_merge_request_discussion_note",
    "ensure_federated_user",
    "mark_merge_request_ready",
    "resolve_merge_request_discussion",
    "set_member",
    "set_merge_request_auto_merge",
    "set_user_state",
    "unapprove_merge_request",
)

connector = Connector(
    verbose_targets=(
        {
            "client_cls": Api,
            "get_client": get_client,
            "manifest": [
                {"method": method, "owner_approval_required": True}
                for method in OWNER_APPROVAL_OPERATIONS
            ],
        },
    ),
    instructions="GitLab API MCP Server - Manage projects, issues, merge requests, branches, and more.",
    tools="gitlab_api.mcp_server",
    extra_registrations=(
        register_scm_normalizer(GitlabEventNormalizer(), scheme="shared_token"),
        # R010: the post-registration alignment serves every tool the
        # annotation and output schema its declaration names, failing closed
        # on a tool no declaration names.
        register_effect_alignment,
        register_dry_run_placement,
    ),
)
