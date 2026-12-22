#!/usr/bin/python

import logging
from typing import Any, TypeVar

from pydantic import ValidationError

logger = logging.getLogger(__name__)

from scion_sdk.exceptions import (
    MissingParameterError,
    ParameterError,
)

from gitlab_api.gitlab_input_models import (
    EpicModel,
    IssueModel,
    LabelModel,
    MilestoneModel,
)
from gitlab_api.gitlab_response_models import (
    Epic,
    Issue,
    Label,
    Milestone,
    Response,
)

T = TypeVar("T")

from gitlab_api.api.api_client_base import GitLabApiBase, segment


class GitLabApiIssues(GitLabApiBase):
    def create_issue(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        labels: list[str] | str | None = None,
        state: str | None = None,
        state_event: str | None = None,
        issue_iid: int | str | None = None,
        assignee_ids: list[int] | None = None,
        milestone_id: int | str | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Create a new issue.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "title": title,
                "description": description,
                "labels": labels,
                "state": state,
                "state_event": state_event,
                "issue_iid": issue_iid,
                "assignee_ids": assignee_ids,
                "milestone_id": milestone_id,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "data": data,
            }.items()
            if v is not None
        }
        issue = IssueModel(**kwargs)
        if issue.project_id is None or issue.title is None:
            raise MissingParameterError(
                "Missing required parameters: project_id and title"
            )
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(issue.project_id)}/issues",
                json=issue.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Issue(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_issues(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        labels: list[str] | str | None = None,
        state: str | None = None,
        state_event: str | None = None,
        issue_iid: int | str | None = None,
        assignee_ids: list[int] | None = None,
        milestone_id: int | str | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get list of issues. Can filter by project_id.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "title": title,
                "description": description,
                "labels": labels,
                "state": state,
                "state_event": state_event,
                "issue_iid": issue_iid,
                "assignee_ids": assignee_ids,
                "milestone_id": milestone_id,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "data": data,
            }.items()
            if v is not None
        }
        issue = IssueModel(**kwargs)
        try:
            endpoint = (
                f"/projects/{segment(issue.project_id)}/issues"
                if issue.project_id
                else "/issues"
            )
            response, data = self._fetch_all_pages(
                endpoint=endpoint,
                model=issue,
                id_field=None,
                id_value=None,
            )
            parsed_data = [Issue(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_group_issues(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        labels: list[str] | str | None = None,
        state: str | None = None,
        state_event: str | None = None,
        issue_iid: int | str | None = None,
        assignee_ids: list[int] | None = None,
        milestone_id: int | str | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get the list of issues for a group (and, by default, its subgroups).

        Args:
            **kwargs: group_id (required) plus optional filters (state, labels,
                assignee_username, milestone, search, order_by, ...).

        Returns:
            Response: A wrapper containing the original response and a list of Issue models.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "title": title,
                "description": description,
                "labels": labels,
                "state": state,
                "state_event": state_event,
                "issue_iid": issue_iid,
                "assignee_ids": assignee_ids,
                "milestone_id": milestone_id,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "data": data,
            }.items()
            if v is not None
        }
        issue = IssueModel(**kwargs)
        if issue.group_id is None:
            raise MissingParameterError("Missing required parameter: group_id")
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/groups/{segment(issue.group_id)}/issues",
                model=issue,
                id_field=None,
                id_value=None,
            )
            parsed_data = [Issue(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_issue(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        labels: list[str] | str | None = None,
        state: str | None = None,
        state_event: str | None = None,
        issue_iid: int | str | None = None,
        assignee_ids: list[int] | None = None,
        milestone_id: int | str | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get a single issue.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "title": title,
                "description": description,
                "labels": labels,
                "state": state,
                "state_event": state_event,
                "issue_iid": issue_iid,
                "assignee_ids": assignee_ids,
                "milestone_id": milestone_id,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "data": data,
            }.items()
            if v is not None
        }
        issue = IssueModel(**kwargs)
        if issue.project_id is None or issue.issue_iid is None:
            raise MissingParameterError(
                "Missing required parameters: project_id and issue_iid"
            )
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(issue.project_id)}/issues/{segment(issue.issue_iid)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Issue(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def update_issue(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        labels: list[str] | str | None = None,
        state: str | None = None,
        state_event: str | None = None,
        issue_iid: int | str | None = None,
        assignee_ids: list[int] | None = None,
        milestone_id: int | str | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Update an issue.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "title": title,
                "description": description,
                "labels": labels,
                "state": state,
                "state_event": state_event,
                "issue_iid": issue_iid,
                "assignee_ids": assignee_ids,
                "milestone_id": milestone_id,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "data": data,
            }.items()
            if v is not None
        }
        issue = IssueModel(**kwargs)
        if issue.project_id is None or issue.issue_iid is None:
            raise MissingParameterError(
                "Missing required parameters: project_id and issue_iid"
            )
        try:
            response = self._session.put(
                url=f"{self.url}/projects/{segment(issue.project_id)}/issues/{segment(issue.issue_iid)}",
                json=issue.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Issue(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_issue(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        labels: list[str] | str | None = None,
        state: str | None = None,
        state_event: str | None = None,
        issue_iid: int | str | None = None,
        assignee_ids: list[int] | None = None,
        milestone_id: int | str | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Delete an issue.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "title": title,
                "description": description,
                "labels": labels,
                "state": state,
                "state_event": state_event,
                "issue_iid": issue_iid,
                "assignee_ids": assignee_ids,
                "milestone_id": milestone_id,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "data": data,
            }.items()
            if v is not None
        }
        issue = IssueModel(**kwargs)
        if issue.project_id is None or issue.issue_iid is None:
            raise MissingParameterError(
                "Missing required parameters: project_id and issue_iid"
            )
        try:
            response = self._session.delete(
                url=f"{self.url}/projects/{segment(issue.project_id)}/issues/{segment(issue.issue_iid)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response, data=None)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def create_label(
        self,
        *,
        project_id: int | str | None = None,
        name: str | None = None,
        color: str | None = None,
        new_name: str | None = None,
        description: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Create a new label.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "name": name,
                "color": color,
                "new_name": new_name,
                "description": description,
                "data": data,
            }.items()
            if v is not None
        }
        label = LabelModel(**kwargs)
        if label.project_id is None or label.name is None or label.color is None:
            raise MissingParameterError(
                "Missing required parameters: project_id, name, color"
            )
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(label.project_id)}/labels",
                json=label.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Label(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_labels(
        self,
        *,
        project_id: int | str | None = None,
        name: str | None = None,
        color: str | None = None,
        new_name: str | None = None,
        description: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get all labels for a project.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "name": name,
                "color": color,
                "new_name": new_name,
                "description": description,
                "data": data,
            }.items()
            if v is not None
        }
        label = LabelModel(**kwargs)
        if label.project_id is None:
            raise MissingParameterError("Missing project_id")
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/projects/{segment(label.project_id)}/labels",
                model=label,
                id_field=None,
                id_value=None,
            )
            parsed_data = [Label(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_label(
        self,
        *,
        project_id: int | str | None = None,
        name: str | None = None,
        color: str | None = None,
        new_name: str | None = None,
        description: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get a specific label by name.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "name": name,
                "color": color,
                "new_name": new_name,
                "description": description,
                "data": data,
            }.items()
            if v is not None
        }
        label = LabelModel(**kwargs)
        if label.project_id is None or label.name is None:
            raise MissingParameterError("Missing project_id or name")
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(label.project_id)}/labels/{segment(label.name)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response, data=Label(**response.json()))
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def update_label(
        self,
        *,
        project_id: int | str | None = None,
        name: str | None = None,
        color: str | None = None,
        new_name: str | None = None,
        description: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Update an existing label.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "name": name,
                "color": color,
                "new_name": new_name,
                "description": description,
                "data": data,
            }.items()
            if v is not None
        }
        label = LabelModel(**kwargs)
        if label.project_id is None or label.name is None:
            raise MissingParameterError("Missing required parameters: project_id, name")
        try:
            response = self._session.put(
                url=f"{self.url}/projects/{segment(label.project_id)}/labels/{segment(label.name)}",
                json=label.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Label(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_label(
        self,
        *,
        project_id: int | str | None = None,
        name: str | None = None,
        color: str | None = None,
        new_name: str | None = None,
        description: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Delete a label.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "name": name,
                "color": color,
                "new_name": new_name,
                "description": description,
                "data": data,
            }.items()
            if v is not None
        }
        label = LabelModel(**kwargs)
        if label.project_id is None or label.name is None:
            raise MissingParameterError("Missing required parameters: project_id, name")
        try:
            response = self._session.delete(
                url=f"{self.url}/projects/{segment(label.project_id)}/labels/{segment(label.name)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response, data=None)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def create_milestone(
        self,
        *,
        project_id: int | str | None = None,
        milestone_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        state_event: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Create a project milestone.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "milestone_id": milestone_id,
                "title": title,
                "description": description,
                "state_event": state_event,
                "data": data,
            }.items()
            if v is not None
        }
        milestone = MilestoneModel(**kwargs)
        if milestone.project_id is None or milestone.title is None:
            raise MissingParameterError(
                "Missing required parameters: project_id, title"
            )
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(milestone.project_id)}/milestones",
                json=milestone.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Milestone(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_milestones(
        self,
        *,
        project_id: int | str | None = None,
        milestone_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        state_event: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get all milestones for a project.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "milestone_id": milestone_id,
                "title": title,
                "description": description,
                "state_event": state_event,
                "data": data,
            }.items()
            if v is not None
        }
        milestone = MilestoneModel(**kwargs)
        if milestone.project_id is None:
            raise MissingParameterError("Missing project_id")
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/projects/{segment(milestone.project_id)}/milestones",
                model=milestone,
                id_field=None,
                id_value=None,
            )
            parsed_data = [Milestone(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_milestone(
        self,
        *,
        project_id: int | str | None = None,
        milestone_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        state_event: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get a specific project milestone.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "milestone_id": milestone_id,
                "title": title,
                "description": description,
                "state_event": state_event,
                "data": data,
            }.items()
            if v is not None
        }
        milestone = MilestoneModel(**kwargs)
        if milestone.project_id is None or milestone.milestone_id is None:
            raise MissingParameterError("Missing project_id or milestone_id")
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(milestone.project_id)}/milestones/{segment(milestone.milestone_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Milestone(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def update_milestone(
        self,
        *,
        project_id: int | str | None = None,
        milestone_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        state_event: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Update a project milestone.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "milestone_id": milestone_id,
                "title": title,
                "description": description,
                "state_event": state_event,
                "data": data,
            }.items()
            if v is not None
        }
        milestone = MilestoneModel(**kwargs)
        if milestone.project_id is None or milestone.milestone_id is None:
            raise MissingParameterError(
                "Missing required parameters: project_id, milestone_id"
            )
        try:
            response = self._session.put(
                url=f"{self.url}/projects/{segment(milestone.project_id)}/milestones/{segment(milestone.milestone_id)}",
                json=milestone.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Milestone(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_milestone(
        self,
        *,
        project_id: int | str | None = None,
        milestone_id: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        state_event: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Delete a project milestone.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "milestone_id": milestone_id,
                "title": title,
                "description": description,
                "state_event": state_event,
                "data": data,
            }.items()
            if v is not None
        }
        milestone = MilestoneModel(**kwargs)
        if milestone.project_id is None or milestone.milestone_id is None:
            raise MissingParameterError(
                "Missing required parameters: project_id, milestone_id"
            )
        try:
            response = self._session.delete(
                url=f"{self.url}/projects/{segment(milestone.project_id)}/milestones/{segment(milestone.milestone_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response, data=None)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def create_epic(
        self,
        *,
        group_id: int | str | None = None,
        epic_iid: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        state_event: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Create a new group epic.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "epic_iid": epic_iid,
                "title": title,
                "description": description,
                "state_event": state_event,
                "data": data,
            }.items()
            if v is not None
        }
        epic = EpicModel(**kwargs)
        if epic.group_id is None or epic.title is None:
            raise MissingParameterError("Missing required parameters: group_id, title")
        try:
            response = self._session.post(
                url=f"{self.url}/groups/{segment(epic.group_id)}/epics",
                json=epic.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Epic(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_epics(
        self,
        *,
        group_id: int | str | None = None,
        epic_iid: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        state_event: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get all epics for a group.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "epic_iid": epic_iid,
                "title": title,
                "description": description,
                "state_event": state_event,
                "data": data,
            }.items()
            if v is not None
        }
        epic = EpicModel(**kwargs)
        if epic.group_id is None:
            raise MissingParameterError("Missing group_id")
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/groups/{segment(epic.group_id)}/epics",
                model=epic,
                id_field=None,
                id_value=None,
            )
            parsed_data = [Epic(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_epic(
        self,
        *,
        group_id: int | str | None = None,
        epic_iid: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        state_event: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get a specific group epic.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "epic_iid": epic_iid,
                "title": title,
                "description": description,
                "state_event": state_event,
                "data": data,
            }.items()
            if v is not None
        }
        epic = EpicModel(**kwargs)
        if epic.group_id is None or epic.epic_iid is None:
            raise MissingParameterError("Missing group_id or epic_iid")
        try:
            response = self._session.get(
                url=f"{self.url}/groups/{segment(epic.group_id)}/epics/{segment(epic.epic_iid)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Epic(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def update_epic(
        self,
        *,
        group_id: int | str | None = None,
        epic_iid: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        state_event: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Update a group epic.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "epic_iid": epic_iid,
                "title": title,
                "description": description,
                "state_event": state_event,
                "data": data,
            }.items()
            if v is not None
        }
        epic = EpicModel(**kwargs)
        if epic.group_id is None or epic.epic_iid is None:
            raise MissingParameterError(
                "Missing required parameters: group_id, epic_iid"
            )
        try:
            response = self._session.put(
                url=f"{self.url}/groups/{segment(epic.group_id)}/epics/{segment(epic.epic_iid)}",
                json=epic.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Epic(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_epic(
        self,
        *,
        group_id: int | str | None = None,
        epic_iid: int | str | None = None,
        title: str | None = None,
        description: str | None = None,
        state_event: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Delete a group epic.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "epic_iid": epic_iid,
                "title": title,
                "description": description,
                "state_event": state_event,
                "data": data,
            }.items()
            if v is not None
        }
        epic = EpicModel(**kwargs)
        if epic.group_id is None or epic.epic_iid is None:
            raise MissingParameterError(
                "Missing required parameters: group_id, epic_iid"
            )
        try:
            response = self._session.delete(
                url=f"{self.url}/groups/{segment(epic.group_id)}/epics/{segment(epic.epic_iid)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response, data=None)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e
