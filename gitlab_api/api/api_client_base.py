#!/usr/bin/python

import logging
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from typing import Any, TypeVar
from urllib.parse import quote, unquote

import requests
from scion_sdk.config import setting
from scion_sdk.tls.profile import ResolvedTLSProfile
from scion_sdk.tls.resolve import resolve_tls_profile

logger = logging.getLogger(__name__)

from scion_sdk.exceptions import (
    AuthError,
    MissingParameterError,
    ParameterError,
    UnauthorizedError,
)

T = TypeVar("T")

DEFAULT_REQUEST_TIMEOUT = 30.0

#: How many pages a list reads when the caller sets no ``max_pages``.
DEFAULT_MAX_PAGES = 10


# Row: CONN-GITLAB-API-R014
def segment(value: Any) -> str:
    """``value`` as one part of a URL path: a project path or a branch with a slash.

    A value that is already encoded stays as it is. An empty value, ``.`` and
    ``..`` would address another object, up to the whole project, and are refused.
    """
    if value is None:
        raise MissingParameterError("The name or id of an object is missing")
    plain = unquote(str(value))
    if plain in {"", ".", ".."}:
        raise ParameterError(f"{plain!r} does not name an object")
    return quote(plain, safe="")


def given(**fields: Any) -> dict[str, Any]:
    """The fields the caller gave."""
    return {name: value for name, value in fields.items() if value is not None}


def segments(path: str) -> str:
    """``path``, with or without a leading slash, as parts of a URL path."""
    return "/".join(segment(part) for part in path.removeprefix("/").split("/"))


def request_timeout() -> float:
    """Seconds every GitLab REST call may take (env ``GITLAB_REQUEST_TIMEOUT``)."""
    value = setting("GITLAB_REQUEST_TIMEOUT", DEFAULT_REQUEST_TIMEOUT, cast=float)
    return value if value > 0 else DEFAULT_REQUEST_TIMEOUT


class _TimeoutSession(requests.Session):
    """A session whose calls carry a timeout unless the caller sets one."""

    def request(self, *args: Any, **kwargs: Any):
        if kwargs.get("timeout") is None:
            kwargs["timeout"] = request_timeout()
        return super().request(*args, **kwargs)


def _normalize_base_url(url: str) -> str:
    """Strip a trailing /api/v4 (with or without slash) and re-append it once."""
    base = url.rstrip("/")
    for suffix in ("/api/v4", "/api/v4/"):
        if url.endswith(suffix):
            base = url[: -len(suffix)]
            break
    return base + "/api/v4"


def _bearer_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def _basic_auth_header(username: str, password: str) -> dict:
    user_pass = f"{username}:{password}".encode()
    user_pass_encoded = b64encode(user_pass).decode()
    return {
        "Authorization": f"Basic {user_pass_encoded}",
        "Content-Type": "application/json",
    }


def _build_auth_headers(
    token: str | None,
    tokens: list | None,
    username: str | None,
    password: str | None,
) -> tuple[dict, list[dict] | None]:
    """Resolve the primary header (+ optional parallel headers) for one auth mode."""
    if token:
        return _bearer_header(token), None
    if tokens:
        headers_parallel = [_bearer_header(t) for t in tokens]
        return headers_parallel[0], headers_parallel
    if username and password:
        return _basic_auth_header(username, password), None
    raise MissingParameterError


class GitLabApiBase:
    def __init__(
        self,
        url: str | None = None,
        username: str | None = None,
        password: str | None = None,
        token: str | None = None,
        tokens: list | None = None,
        tls_profile: ResolvedTLSProfile | None = None,
        debug: bool = False,
    ):
        self._configure_logging(debug)
        if url is None:
            raise MissingParameterError

        self._session = _TimeoutSession()
        self.url = _normalize_base_url(url)
        self.headers, self.headers_parallel = _build_auth_headers(
            token, tokens, username, password
        )
        self.tls_profile = tls_profile or resolve_tls_profile("GITLAB")
        self.tls_profile.configure_requests_session(self._session)
        self.debug = debug
        self._current_header_index = 0

        self._verify_connectivity()

    @staticmethod
    def _configure_logging(debug: bool) -> None:
        if debug:
            logger.setLevel(logging.DEBUG)
            logger.debug("Debug mode enabled")
        else:
            logger.setLevel(logging.ERROR)

    @staticmethod
    def _raise_for_auth_status(response: requests.Response) -> None:
        if response.status_code in (401, 403):
            logger.error("GitLab request rejected by authentication or authorization")
            raise AuthError if response.status_code == 401 else UnauthorizedError
        elif response.status_code == 404:
            logger.error("GitLab resource lookup failed")
            raise ParameterError

    def _verify_connectivity(self) -> None:
        headers_to_check = (
            self.headers_parallel if self.headers_parallel else [self.headers]
        )
        for header in headers_to_check:
            response = self._session.get(
                url=f"{self.url}/projects",
                headers=header,
                timeout=10,
            )
            self._raise_for_auth_status(response)

    def switch_to_next_headers(self) -> bool:
        """
        Switches self.headers to the next set of headers in self.headers_parallel.

        Returns:
        - bool: True if headers were switched, False if no switch occurred (e.g., no parallel headers).
        """
        if not self.headers_parallel or len(self.headers_parallel) <= 1:
            logging.debug("No parallel headers available to switch to.")
            return False

        self._current_header_index = (self._current_header_index + 1) % len(
            self.headers_parallel
        )
        self.headers = self.headers_parallel[self._current_header_index]
        logging.debug(f"Switched to headers at index {self._current_header_index}")
        return True

    @staticmethod
    def _page_params(model: Any, page: int) -> dict[str, Any]:
        """The filters of ``model`` for one page; every list takes the paging."""
        params = dict(getattr(model, "api_parameters", None) or {})
        size = getattr(model, "per_page", None) or params.get("per_page") or 100
        return params | {"page": page, "per_page": size}

    def _fetch_page(
        self, endpoint: str, model: Any, header: dict, page: int, filters: dict
    ) -> tuple[requests.Response, list[dict]]:
        """One page of a list. A refused request raises; it is not an empty list."""
        response = self._session.get(
            url=f"{self.url}{endpoint}",
            params=self._page_params(model, page) | filters,
            headers=header,
        )
        response.raise_for_status()
        rows = response.json()
        return response, rows if isinstance(rows, list) else []

    def _follow_pages(
        self,
        endpoint: str,
        model: Any,
        response: requests.Response,
        rows: list[dict],
        count: int,
        filters: dict,
    ) -> tuple[requests.Response, list[dict]]:
        """The further pages of a list so long that GitLab states no total."""
        for _ in range(count - 1):
            following = response.headers.get("X-Next-Page")
            if not following:
                break
            response, more = self._fetch_page(
                endpoint, model, self.headers, int(following), filters
            )
            rows = rows + more
        return response, rows

    # Row: CONN-GITLAB-API-R013
    def _fetch_all_pages(
        self,
        endpoint: str,
        model: Any,
        id_field: str | None = None,
        id_value: Any | None = None,
        filters: dict[str, Any] | None = None,
    ) -> tuple[requests.Response, list[dict]]:
        """The rows from ``model.page`` on, in order, at most ``max_pages`` pages.

        Without ``max_pages`` it reads up to :data:`DEFAULT_MAX_PAGES` pages. A
        page that fails raises, so a list is never silently incomplete. The
        response is that of the last page read: its headers name the next one.
        """
        if id_field and getattr(model, id_field) is None:
            raise MissingParameterError
        headers = self.headers_parallel or [self.headers]
        if "{id}" in endpoint:
            endpoint = endpoint.replace("{id}", segment(id_value))
        first = getattr(model, "page", None) or 1
        filters = given(**(filters or {}))
        response, rows = self._fetch_page(endpoint, model, headers[0], first, filters)
        count = getattr(model, "max_pages", None) or DEFAULT_MAX_PAGES
        if "X-Total-Pages" not in response.headers:
            return self._follow_pages(endpoint, model, response, rows, count, filters)
        total = int(response.headers["X-Total-Pages"] or 1)
        rest = range(first + 1, min(total, first + count - 1) + 1)
        if rest:
            with ThreadPoolExecutor(max_workers=len(headers)) as executor:
                pages = list(
                    executor.map(
                        lambda page: self._fetch_page(
                            endpoint, model, headers[page % len(headers)], page, filters
                        ),
                        rest,
                    )
                )
            response = pages[-1][0]
            rows = rows + [row for _, more in pages for row in more]
        return response, rows
