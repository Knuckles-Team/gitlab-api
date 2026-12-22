"""Finds operations of an HTTP client that cannot work, without a server.

Nothing here names a connector. ``missing_fields`` reads the source: an operation
builds ``model = SomeModel(**kwargs)`` and then uses ``model.field``; a field the
model does not have fails on every call. ``FakeServer`` and ``call`` run each
operation offline: the request it sends is kept, lists have three pages, and an
operation that sends nothing or fails on its answer is reported.
"""

from __future__ import annotations

import ast
import inspect
import json
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

import requests
from pydantic import BaseModel


def _built_models(
    function: ast.FunctionDef, models: Mapping[str, type[BaseModel]]
) -> dict[str, type[BaseModel]]:
    """The input model behind each local name of ``function``."""
    return {
        node.targets[0].id: models[node.value.func.id]
        for node in ast.walk(function)
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id in models
    }


def missing_fields(sources: Iterable[Path], module: Any) -> dict[str, set[str]]:
    """Per operation, the model fields its code uses that the model lacks."""
    models = {
        name: value
        for name, value in vars(module).items()
        if isinstance(value, type) and issubclass(value, BaseModel)
    }
    found: dict[str, set[str]] = {}
    for source in sources:
        tree = ast.parse(source.read_text(encoding="utf-8"))
        for function in ast.walk(tree):
            if not isinstance(function, ast.FunctionDef):
                continue
            built = _built_models(function, models)
            for node in ast.walk(function):
                if not (
                    isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id in built
                ):
                    continue
                model = built[node.value.id]
                if node.attr not in model.model_fields and not hasattr(
                    model, node.attr
                ):
                    found.setdefault(function.name, set()).add(
                        f"{model.__name__}.{node.attr}"
                    )
    return found


def operations(client: type) -> dict[str, Callable[..., Any]]:
    """The public methods of ``client``."""
    return {
        name: method
        for name, method in inspect.getmembers(client, inspect.isfunction)
        if not name.startswith("_")
    }


def arguments(method: Callable[..., Any], values: Mapping[str, Any]) -> dict[str, Any]:
    """The values of ``values`` that ``method`` has a parameter for."""
    return {k: v for k, v in values.items() if k in inspect.signature(method).parameters}


class FakeServer:
    """Answers with one object, a row per page of a list, or nothing to a delete."""

    def __init__(self, monkeypatch: Any, *, pages: int = 3) -> None:
        self.pages = pages
        self.reply: Any = None
        self.row_id: Callable[[int], Any] = int
        self.requests: list[tuple[str, str, dict[str, Any]]] = []
        for verb in ("get", "post", "put", "patch", "delete"):
            monkeypatch.setattr(requests.Session, verb, self._send(verb.upper()))

    def _send(self, verb: str) -> Callable[..., requests.Response]:
        def send(session: Any, *args: Any, **kwargs: Any) -> requests.Response:
            url = kwargs.get("url") or args[0]
            self.requests.append(
                (
                    verb,
                    url,
                    {
                        k: kwargs.get(k)
                        for k in ("params", "json", "data", "files", "headers")
                    },
                )
            )
            page = (kwargs.get("params") or {}).get("page")
            answer = requests.Response()
            answer.status_code = 200
            answer.headers["Content-Type"] = "application/json"
            if self.reply is not None:
                body = self.reply
            elif page:
                answer.headers["X-Total-Pages"] = str(self.pages)
                following = str(page + 1) if page < self.pages else ""
                answer.headers["X-Next-Page"] = following
                body = [{"id": self.row_id(page), "name": "zz"}]
            else:
                body = {"id": 1, "name": "zz"}
            answer._content = json.dumps(body).encode()
            if verb == "DELETE" and self.reply is None:
                answer.status_code, answer._content = 204, b""
            return answer

        return send

    def pages_read(self) -> list[int]:
        """The page of every list request, in the order of the pages."""
        asked = [(sent["params"] or {}).get("page") for _, _, sent in self.requests]
        return sorted(page for page in asked if page)


def call(method: Callable[..., Any], given: Mapping[str, Any]) -> tuple[Any, str]:
    """The answer of ``method``, or the error that stopped it."""
    try:
        return method(**given), ""
    except Exception as error:
        return None, f"{type(error).__name__}: {error}"[:300]


def _candidates(annotation: str) -> list[Any]:
    """Plain values that fit a parameter's annotation."""
    found: list[Any] = []
    if "dict" in annotation:
        found += [[{"k": "v"}]] if "list" in annotation else [{"k": "v"}]
    if "list" in annotation:
        found += [["zz"], [41]]
    if "bool" in annotation:
        found += [True, False]
    if "int" in annotation or "float" in annotation:
        found += [41]
    if "str" in annotation:
        found += ["zz"]
    return found or ["zz"]


def unsent_parameters(
    server: FakeServer,
    method: Callable[..., Any],
    given: Mapping[str, Any],
    special: Mapping[str, Any],
) -> dict[str, str]:
    """The parameters of the bound ``method`` that change nothing in its requests.

    Each one is added alone to ``given``, or left out when it is part of it.
    ``special`` holds a value for a parameter that accepts only named ones. Every
    value the operation accepts must show, so a filter that is lost when it is
    false is reported too. The default of a parameter need not show.
    """

    def requests_of(arguments_given: Mapping[str, Any]) -> tuple[Any, str]:
        server.requests.clear()
        _, error = call(method, arguments_given)
        return repr(sorted(server.requests, key=repr)), error

    found: dict[str, str] = {}
    plain, error = requests_of(given)
    assert not error, error
    for name, parameter in inspect.signature(method).parameters.items():
        if name in given:
            without = {key: value for key, value in given.items() if key != name}
            sent, error = requests_of(without)
            if sent == plain and not error:
                found[name] = "leaving it out changes nothing"
            continue
        values = (
            [special[name]]
            if name in special
            else _candidates(str(parameter.annotation))
        )
        results = [
            requests_of({**given, name: value})
            for value in values
            if value is not parameter.default
        ]
        accepted = [sent for sent, refused in results if not refused]
        if not accepted:
            found[name] = f"no value is accepted: {results[0][1]}"
        elif plain in accepted:
            found[name] = "it does not reach the request"
    return found
