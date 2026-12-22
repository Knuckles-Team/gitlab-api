"""Every operation sends its request and accepts the answer, on every page."""

from __future__ import annotations

import secrets
from pathlib import Path
from typing import Any

import pytest
import requests
from scion_sdk.exceptions import MissingParameterError, ParameterError

from gitlab_api import gitlab_input_models
from gitlab_api.api_client import Api
from tests.operation_probe import (
    FakeServer,
    arguments,
    call,
    missing_fields,
    operations,
    unsent_parameters,
)

SOURCES = sorted((Path(__file__).parent.parent / "gitlab_api" / "api").glob("*.py"))
PROJECT = "group/sub/app"
ENCODED = "group%2Fsub%2Fapp"

#: Not GitLab calls, or covered with their recorded replies in
#: test_person_lifecycle*.py and test_merge_request_tools.py.
ELSEWHERE = {
    "switch_to_next_headers",
    "close_merge_request",
    "create_merge_request_discussion_note",
    "ensure_federated_user",
    "find_user",
    "mark_merge_request_ready",
    "resolve_merge_request_discussion",
    "set_member",
    "set_merge_request_auto_merge",
    "set_user_state",
}
#: Takes the caller's own method, path and body.
ASIDE = {"api_request"}
#: One valid value per parameter name that some operation requires.
VALUES: dict[str, Any] = {
    "project_id": PROJECT,
    "group_id": 9,
    "approval_rule_id": 3,
    "body": "text",
    "branch": "fix/one",
    "color": "#ffffff",
    "commit_hash": "abc123",
    "content": "text",
    "deploy_token_id": 4,
    "direct_asset_path": "bin/app",
    "endpoint": "version",
    "environment_id": 5,
    "epic_iid": 6,
    "file_name": "a.txt",
    "issue_iid": 7,
    "job_id": 8,
    "key": "KEY",
    "merge_request_iid": 12,
    "method": "GET",
    "milestone_id": 13,
    "name": "zz",
    "namespace_id": 14,
    "note_id": 15,
    "package_name": "app",
    "package_version": "1.0",
    "pipeline_id": 16,
    "pipeline_schedule_id": 17,
    "ref": "main",
    "runner_id": 18,
    "scopes": "read_repository",
    "slug": "home",
    "snippet_id": 19,
    "source_branch": "fix/one",
    "tag": "v1",
    "tag_name": "v1",
    "target_branch": "main",
    "title": "zz",
    "token": "minted",
    "user_id": 20,
    "vulnerability_id": 21,
}
#: What single operations need beside VALUES.
EXTRA: dict[str, dict[str, Any]] = {
    "create_user": {"email": "a@example.org", "username": "a", "password": "minted"},
    "pause_runner": {"active": False},
    "share_project": {"group_access": 30},
    "publish_repository_package": {"file_name": "a.txt"},
    "upload_wiki_page_attachment": {"file": "a.txt"},
}

#: The deletes that GitLab documents with a body; every other one answers 204.
ANSWERED_DELETES = {"delete_merged_branches", "delete_stopped_environments"}

#: Values of the parameters that accept only named ones, for all operations and
#: for single ones.
NAMED: dict[str, Any] = {
    "page": 2,
    "per_page": 7,
    "max_pages": 3,
    "author_email": "a@example.org",
    "container_registry_access_level": "private",
    "encoding": "base64",
    "line_type": "new",
    "report_type": "code_coverage",
    "rule_type": "report_approver",
    "select": "package_file",
    "sort": "desc",
    "state": "opened",
    "states": "stopped",
    "two_factor": "enabled",
    "visibility": "private",
    "wip": "no",
}
NAMED_HERE: dict[str, dict[str, Any]] = {
    "get_group_runners": {"status": "online"},
    "get_merge_requests": {"scope": "reviews_for_me"},
    "get_nested_projects_by_group": {"order_by": "path"},
    "get_pipeline_jobs": {"scope": ["failed", "skipped"]},
    "get_project_contributors": {"order_by": "commits"},
    "get_project_jobs": {"scope": "failed"},
    "get_project_merge_requests": {"scope": "all"},
    "get_project_runners": {"status": "online"},
    "get_projects": {"order_by": "last_activity_at"},
    "get_releases": {"order_by": "released_at"},
    "get_repository_packages": {"status": "deprecated"},
    "get_runner_jobs": {"status": "online"},
    "get_runners": {"status": "stale"},
    "get_users": {"order_by": "name"},
    "post_build_status_to_commit": {"state": "skipped"},
}

#: Requests of operations that never reached GitLab, or reached a wrong address:
#: operation -> (arguments, verb, path, body), as the GitLab API documents them.
DOCUMENTED: dict[str, tuple[dict[str, Any], str, str, Any]] = {
    "create_tag": (
        {"tag": "v1", "ref": "main", "message": "why"},
        "POST",
        "/repository/tags",
        {"tag_name": "v1", "ref": "main", "message": "why"},
    ),
    "get_tag": ({"tag": "a/b"}, "GET", "/repository/tags/a%2Fb", None),
    "delete_tag": ({"tag": "v1"}, "DELETE", "/repository/tags/v1", None),
    "protect_tag": ({"tag": "v*"}, "POST", "/protected_tags", {"name": "v*"}),
    "unprotect_tag": ({"tag": "v*"}, "DELETE", "/protected_tags/v%2A", None),
    "protect_branch": (
        {"branch": "main"},
        "POST",
        "/protected_branches",
        {"name": "main"},
    ),
    "require_code_owner_approvals_single_branch": (
        {"branch": "main"},
        "PATCH",
        "/protected_branches/main",
        {"code_owner_approval_required": True},
    ),
    "get_branch": (
        {"branch": "fix/one"},
        "GET",
        "/repository/branches/fix%2Fone",
        None,
    ),
    "run_project_job": (
        {"job_id": 8, "job_variable_attributes": {"A": 1}},
        "POST",
        "/jobs/8/play",
        {"job_variables_attributes": [{"key": "A", "value": "1"}]},
    ),
    "delete_project_deploy_token": (
        {"deploy_token_id": 4},
        "DELETE",
        "/deploy_tokens/4",
        None,
    ),
    "take_pipeline_schedule_ownership": (
        {"pipeline_schedule_id": 17},
        "POST",
        "/pipeline_schedules/17/take_ownership",
        None,
    ),
    "get_label": ({"name": "to do"}, "GET", "/labels/to%20do", None),
    "delete_label": ({"name": "to do"}, "DELETE", "/labels/to%20do", None),
    "get_commit_gpg_signature": (
        {"commit_hash": "abc"},
        "GET",
        "/repository/commits/abc/signature",
        None,
    ),
    "download_release_asset": (
        {"tag_name": "v1", "direct_asset_path": "bin/app"},
        "GET",
        "/releases/v1/downloads/bin/app",
        None,
    ),
    "get_latest_release_asset": (
        {"direct_asset_path": "/bin/app"},
        "GET",
        "/releases/permalink/latest/downloads/bin/app",
        None,
    ),
}

#: Replies in the shape GitLab documents, for the operations that refused them.
REPLIES: dict[str, tuple[Any, str, Any]] = {
    "get_project_members": ([{"id": 1, "access_level": 30}], "access_level", 30),
    "get_group_members": ([{"id": 1, "access_level": 30}], "access_level", 30),
    "get_commit_references": ([{"type": "branch", "name": "main"}], "name", "main"),
    "get_commit_discussions": (
        [{"id": "4604744a", "individual_note": True, "notes": [{"id": 3}]}],
        "id",
        "4604744a",
    ),
}


@pytest.fixture
def server(monkeypatch) -> FakeServer:
    return FakeServer(monkeypatch)


@pytest.fixture
def api(server: FakeServer) -> Api:
    client = Api(url="https://gitlab.example.org", token=secrets.token_hex())
    server.requests.clear()
    return client


# spec: CONN-GITLAB-API-R013
@pytest.mark.spec("CONN-GITLAB-API-R013")
def test_the_input_models_hold_every_field_the_code_uses() -> None:
    assert missing_fields(SOURCES, gitlab_input_models) == {}


# spec: CONN-GITLAB-API-R013
@pytest.mark.spec("CONN-GITLAB-API-R013")
@pytest.mark.parametrize("name", sorted(set(operations(Api)) - ELSEWHERE))
def test_the_operation_works_on_every_page(server, api, name) -> None:
    method = getattr(api, name)
    if name in ANSWERED_DELETES:
        server.reply = {"message": "202 Accepted"}
    if name == "get_commit_discussions":
        server.row_id = str  # the only list whose ids are text
    _, error = call(method, arguments(method, VALUES | EXTRA.get(name, {})))
    assert error == ""
    assert server.requests, "no request was sent"
    pages = server.pages_read()
    if name == "get_nested_projects_by_group":
        pages = sorted(set(pages))  # one list for each of its groups
    assert pages in ([], [1, 2, 3])
    for _, url, _ in server.requests:
        assert PROJECT not in url


# spec: CONN-GITLAB-API-R016
@pytest.mark.spec("CONN-GITLAB-API-R016")
@pytest.mark.parametrize("name", sorted(set(operations(Api)) - ELSEWHERE - ASIDE))
def test_a_tool_lists_only_what_it_sends(server, api, name) -> None:
    server.pages = 12
    if name in ANSWERED_DELETES:
        server.reply = {"message": "202 Accepted"}
    if name in {"cherry_pick_commit", "revert_commit"}:
        server.reply = {"dry_run": "success"}
    if name == "get_commit_discussions":
        server.row_id = str
    method = getattr(api, name)
    given = arguments(method, VALUES | EXTRA.get(name, {}))
    if name == "delete_runner":
        del given["runner_id"]  # a runner is named by its id or by its token
    special = NAMED | NAMED_HERE.get(name, {})
    assert unsent_parameters(server, method, given, special) == {}


# spec: CONN-GITLAB-API-R016
@pytest.mark.spec("CONN-GITLAB-API-R016")
def test_a_list_without_a_filter_names_none(server, api) -> None:
    api.get_projects(max_pages=1)
    api.get_issues(project_id=PROJECT, state="all", max_pages=1)
    projects, issues = server.requests
    assert projects[2]["params"] == {"page": 1, "per_page": 100}
    assert issues[1].endswith(f"/projects/{ENCODED}/issues")
    assert issues[2]["params"]["state"] == "all"


# spec: CONN-GITLAB-API-R017
@pytest.mark.spec("CONN-GITLAB-API-R017")
def test_a_list_that_goes_on_names_its_next_page(server, api) -> None:
    server.pages = 12
    assert api.get_projects().next_page == 11
    assert api.get_projects(page=11).next_page is None
    assert api.get_projects(page=2, max_pages=3).next_page == 5
    assert api.get_project(project_id=7).next_page is None
    assert api.get_projects().model_dump()["next_page"] == 11


# spec: CONN-GITLAB-API-R013
@pytest.mark.spec("CONN-GITLAB-API-R013")
def test_an_operation_without_its_object_sends_nothing(server, api) -> None:
    for incomplete in (
        lambda: api.get_commit(project_id=7),
        lambda: api.create_commit_comment(project_id=7, note="text"),
        lambda: api.revert_commit(project_id=7, branch="main"),
    ):
        with pytest.raises(MissingParameterError):
            incomplete()
    assert not server.requests


# spec: CONN-GITLAB-API-R013
@pytest.mark.spec("CONN-GITLAB-API-R013")
def test_a_list_reads_the_pages_asked_for_in_order(server, api) -> None:
    def rows(**paging: int) -> list[int | None]:
        return [tag.id for tag in api.get_projects(**paging).data]

    server.pages = 12
    assert rows() == list(range(1, 11))
    assert rows(max_pages=2) == [1, 2]
    assert rows(page=11) == [11, 12]
    assert rows(page=3, max_pages=1) == [3]


# spec: CONN-GITLAB-API-R013
@pytest.mark.spec("CONN-GITLAB-API-R013")
@pytest.mark.parametrize("refused", [1, 2])
def test_a_failed_page_is_never_an_incomplete_list(
    monkeypatch, server, api, refused
) -> None:
    answer = requests.Session.get

    def refuse_one(session: Any, **kwargs: Any) -> requests.Response:
        response = answer(session, **kwargs)
        if kwargs["params"]["page"] == refused:
            response.status_code = 500
        return response

    monkeypatch.setattr(requests.Session, "get", refuse_one)
    with pytest.raises(requests.HTTPError):
        api.get_projects()


# spec: CONN-GITLAB-API-R013
@pytest.mark.spec("CONN-GITLAB-API-R013")
def test_a_list_without_a_stated_total_follows_the_next_page(monkeypatch, api) -> None:
    def get(session: Any, **kwargs: Any) -> requests.Response:
        page = kwargs["params"]["page"]
        response = requests.Response()
        response.status_code = 200
        response._content = f'[{{"id": {page}}}]'.encode()
        response.headers["X-Next-Page"] = str(page + 1) if page < 4 else ""
        return response

    monkeypatch.setattr(requests.Session, "get", get)
    assert [p.id for p in api.get_projects().data] == [1, 2, 3, 4]
    assert [p.id for p in api.get_projects(max_pages=2).data] == [1, 2]


# spec: CONN-GITLAB-API-R014
@pytest.mark.spec("CONN-GITLAB-API-R014")
@pytest.mark.parametrize("project", [PROJECT, ENCODED])
@pytest.mark.parametrize("name", sorted(DOCUMENTED))
def test_the_request_is_the_documented_one(server, api, name, project) -> None:
    given, verb, path, body = DOCUMENTED[name]
    getattr(api, name)(project_id=project, **given)
    [(sent_verb, url, sent)] = server.requests
    root = f"https://gitlab.example.org/api/v4/projects/{ENCODED}"
    assert (sent_verb, url, sent["json"]) == (verb, root + path, body)


# spec: CONN-GITLAB-API-R014
@pytest.mark.spec("CONN-GITLAB-API-R014")
@pytest.mark.parametrize("name", sorted(REPLIES))
def test_the_documented_reply_is_accepted(server, api, name) -> None:
    server.reply, field, value = REPLIES[name]
    method = getattr(api, name)
    rows = method(**arguments(method, VALUES)).data
    assert getattr(rows[0], field) == value


# spec: CONN-GITLAB-API-R014
@pytest.mark.spec("CONN-GITLAB-API-R014")
def test_names_and_formats_travel_as_gitlab_reads_them(server, api) -> None:
    api.create_release(project_id=7, tag_name="v1", name="First")
    api.create_wiki_page(project_id=7, title="a", content="b", format_type="org")
    release, page = (sent["json"] for _, _, sent in server.requests)
    assert release["name"] == "First"
    assert page["format"] == "org" and "format_type" not in page


# spec: CONN-GITLAB-API-R015
@pytest.mark.spec("CONN-GITLAB-API-R015")
@pytest.mark.parametrize(
    "given", [{"content": "text"}, {"content": "dGV4dA==", "encoding": "base64"}]
)
def test_an_uploaded_file_holds_its_content(server, api, given) -> None:
    api.publish_repository_package(
        project_id=7,
        package_name="app",
        package_version="1.0",
        file_name="a.txt",
        select="package_file",
        **given,
    )
    api.upload_wiki_page_attachment(project_id=7, file="a.txt", branch="main", **given)
    package, attachment = (
        requests.Request(verb, url, **sent).prepare()
        for verb, url, sent in server.requests
    )
    assert package.url.endswith("/generic/app/1.0/a.txt?select=package_file")
    assert package.body == b"text"
    kind, boundary = attachment.headers["Content-Type"].split("; boundary=")
    assert kind == "multipart/form-data" and boundary.encode() in attachment.body
    assert b'filename="a.txt"' in attachment.body and b"text" in attachment.body
    assert b'name="branch"\r\n\r\nmain' in attachment.body


# spec: CONN-GITLAB-API-R015
@pytest.mark.spec("CONN-GITLAB-API-R015")
def test_a_file_without_usable_content_is_not_uploaded(server, api) -> None:
    package = {"package_name": "app", "package_version": "1", "file_name": "a.txt"}
    with pytest.raises(MissingParameterError):
        api.publish_repository_package(project_id=7, **package)
    with pytest.raises(MissingParameterError):
        api.upload_wiki_page_attachment(project_id=7, file="a.txt")
    with pytest.raises(ParameterError):
        api.publish_repository_package(
            project_id=7, **package, content="%", encoding="base64"
        )
    assert not server.requests


# spec: CONN-GITLAB-API-R014
@pytest.mark.spec("CONN-GITLAB-API-R014")
@pytest.mark.parametrize("name", ["", ".", "..", "%2E%2e"])
def test_a_name_never_addresses_another_object(server, api, name) -> None:
    for refused in (
        lambda: api.delete_label(project_id=7, name=name),
        lambda: api.delete_branch(project_id=7, branch=name),
        lambda: api.delete_project(project_id=name),
        lambda: api.get_latest_release_asset(
            project_id=7, direct_asset_path=f"bin/{name}/app"
        ),
    ):
        with pytest.raises(ParameterError):
            refused()
    assert not server.requests
