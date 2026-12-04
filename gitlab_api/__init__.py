#!/usr/bin/env python

from scion_sdk.connector import Connector
from scion_sdk.scm import register_scm_normalizer

from gitlab_api.api_client import Api
from gitlab_api.auth import get_client
from gitlab_api.scm_events import GitlabEventNormalizer

#: Operations the SDK refuses to serve unless they declare the owner-approval
#: flag (SCION-SCM-R003.3): every non-read method whose name holds the
#: ``merge`` token.
OWNER_APPROVAL_OPERATIONS: tuple[str, ...] = (
    "accept_merge_request",
    "approve_merge_request",
    "close_merge_request",
    "create_merge_request",
    "create_merge_request_discussion_note",
    "mark_merge_request_ready",
    "resolve_merge_request_discussion",
    "set_merge_request_auto_merge",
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
    ),
)
