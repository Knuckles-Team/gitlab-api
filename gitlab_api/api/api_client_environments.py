#!/usr/bin/python

import logging
from typing import Any, TypeVar

import requests
from pydantic import ValidationError

logger = logging.getLogger(__name__)

from scion_sdk.exceptions import (
    MissingParameterError,
    ParameterError,
)

from gitlab_api.gitlab_input_models import (
    DeployTokenModel,
    ProjectModel,
    ReleaseModel,
)
from gitlab_api.gitlab_response_models import (
    DeployToken,
    Environment,
    Release,
    Response,
    StoppedEnvironmentsDeletion,
)

T = TypeVar("T")

from gitlab_api.api.api_client_base import GitLabApiBase, segment, segments


class GitLabApiEnvironments(GitLabApiBase):
    def get_deploy_tokens(
        self,
        *,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Get all deploy tokens.

        Args:
            **kwargs: Additional parameters for the request.

        Returns:
            Response: A wrapper containing the original response and a list of DeployToken models.

        Raises:
            ParameterError: If the request fails or returns invalid data.
        """
        kwargs = {
            k: v
            for k, v in {
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
            }.items()
            if v is not None
        }
        deploy_token = DeployTokenModel(**kwargs)
        try:
            response, data = self._fetch_all_pages(
                endpoint="/deploy_tokens",
                model=deploy_token,
                id_field=None,
                id_value=None,
            )
            parsed_data = [DeployToken(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e
        except requests.RequestException as e:
            raise ParameterError(
                f"Failed to get deploy tokens: {type(e).__name__}"
            ) from e

    def get_environments(
        self,
        *,
        project_id: int | str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
        name: str | None = None,
        search: str | None = None,
        states: str | None = None,
    ) -> Response:
        """
        Get a list of environments for a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id).

        Returns:
            Response: A wrapper containing the original response and a list of Environment models.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
                "name": name,
                "search": search,
                "states": states,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/projects/{segment(project.project_id)}/environments",
                model=project,
                id_field="project_id",
                id_value=project.project_id,
                filters={"name": project.name},
            )
            parsed_data = [Environment(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_environment(
        self,
        *,
        project_id: int | str | None = None,
        environment_id: int | str | None = None,
    ) -> Response:
        """
        Get details of a specific environment.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, environment_id).

        Returns:
            Response: A wrapper containing the original response and an Environment model.

        Raises:
            MissingParameterError: If the project_id or environment_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "environment_id": environment_id,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.environment_id is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(project.project_id)}/environments/{segment(project.environment_id)}",
                headers=self.headers,
                params=project.api_parameters,
            )
            response.raise_for_status()
            parsed_data = Environment(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def create_environment(
        self,
        *,
        project_id: int | str | None = None,
        description: str | None = None,
        name: str | None = None,
        cluster_agent_id: str | None = None,
        external_url: str | None = None,
        tier: str | None = None,
        kubernetes_namespace: str | None = None,
        flux_resource_path: str | None = None,
        auto_stop_setting: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Create a new environment for a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, name).

        Returns:
            Response: A wrapper containing the original response and an Environment model.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "description": description,
                "name": name,
                "cluster_agent_id": cluster_agent_id,
                "external_url": external_url,
                "tier": tier,
                "kubernetes_namespace": kubernetes_namespace,
                "flux_resource_path": flux_resource_path,
                "auto_stop_setting": auto_stop_setting,
                "data": data,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(project.project_id)}/environments",
                headers=self.headers,
                json=project.data,
            )
            response.raise_for_status()
            parsed_data = Environment(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def update_environment(
        self,
        *,
        project_id: int | str | None = None,
        description: str | None = None,
        environment_id: int | str | None = None,
        cluster_agent_id: str | None = None,
        external_url: str | None = None,
        tier: str | None = None,
        kubernetes_namespace: str | None = None,
        flux_resource_path: str | None = None,
        auto_stop_setting: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Update an existing environment for a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, environment_id).

        Returns:
            Response: A wrapper containing the original response and an Environment model.

        Raises:
            MissingParameterError: If the project_id or environment_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "description": description,
                "environment_id": environment_id,
                "cluster_agent_id": cluster_agent_id,
                "external_url": external_url,
                "tier": tier,
                "kubernetes_namespace": kubernetes_namespace,
                "flux_resource_path": flux_resource_path,
                "auto_stop_setting": auto_stop_setting,
                "data": data,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.environment_id is None:
            raise MissingParameterError
        try:
            response = self._session.put(
                url=f"{self.url}/projects/{segment(project.project_id)}/environments/{segment(project.environment_id)}",
                headers=self.headers,
                json=project.data,
            )
            response.raise_for_status()
            parsed_data = Environment(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_environment(
        self,
        *,
        project_id: int | str | None = None,
        environment_id: int | str | None = None,
    ) -> Response:
        """
        Delete an environment for a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, environment_id).

        Returns:
            Response: A wrapper containing the original response (no data for successful deletion).

        Raises:
            MissingParameterError: If the project_id or environment_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "environment_id": environment_id,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.environment_id is None:
            raise MissingParameterError
        try:
            response = self._session.delete(
                url=f"{self.url}/projects/{segment(project.project_id)}/environments/{segment(project.environment_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def stop_environment(
        self,
        *,
        project_id: int | str | None = None,
        environment_id: int | str | None = None,
        force: bool | None = None,
    ) -> Response:
        """
        Stop an environment for a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, environment_id).

        Returns:
            Response: A wrapper containing the original response and an Environment model.

        Raises:
            MissingParameterError: If the project_id or environment_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "environment_id": environment_id,
                "force": force,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.environment_id is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(project.project_id)}/environments/{segment(project.environment_id)}/stop",
                headers=self.headers,
                params=project.api_parameters,
            )
            response.raise_for_status()
            parsed_data = Environment(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def stop_stale_environments(
        self,
        *,
        project_id: int | str | None = None,
        before: str | None = None,
    ) -> Response:
        """
        Stop stale environments for a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id).

        Returns:
            Response: A wrapper containing the original response (no data for successful operation).

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "before": before,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(project.project_id)}/environments/stop_stale",
                headers=self.headers,
                params=project.api_parameters,
            )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_stopped_environments(
        self,
        *,
        project_id: int | str | None = None,
        before: str | None = None,
        limit: int | None = None,
        dry_run: bool = True,
    ) -> Response:
        """
        Schedule the stopped review-app environments of a project for deletion.

        ``dry_run`` is always sent. The default ``true`` deletes nothing and
        lists what would be deleted; ``dry_run=false`` schedules the deletion.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id).

        Returns:
            Response: A wrapper containing the original response and the
            environments GitLab scheduled, or would schedule.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "before": before,
                "limit": limit,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        # Row: CONN-GITLAB-API-R011
        if project.project_id is None:
            raise MissingParameterError
        try:
            response = self._session.delete(
                url=f"{self.url}/projects/{segment(project.project_id)}/environments/review_apps",
                headers=self.headers,
                params=project.api_parameters | {"dry_run": str(dry_run).lower()},
            )
            response.raise_for_status()
            return Response(
                response=response,
                data=StoppedEnvironmentsDeletion.from_answer(
                    response.json(), dry_run=dry_run
                ),
            )
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_protected_environments(
        self,
        *,
        project_id: int | str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Get a list of protected environments for a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id).

        Returns:
            Response: A wrapper containing the original response and a list of Environment models.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/projects/{segment(project.project_id)}/protected_environments",
                model=project,
                id_field="project_id",
                id_value=project.project_id,
            )
            parsed_data = [Environment(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_protected_environment(
        self,
        *,
        project_id: int | str | None = None,
        name: str | None = None,
    ) -> Response:
        """
        Get details of a specific protected environment.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, name).

        Returns:
            Response: A wrapper containing the original response and an Environment model.

        Raises:
            MissingParameterError: If the project_id or name is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "name": name,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.name is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(project.project_id)}/protected_environments/{segment(project.name)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Environment(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def protect_environment(
        self,
        *,
        project_id: int | str | None = None,
        name: str | None = None,
        deploy_access_levels: list[dict[str, Any]] | None = None,
        approval_rules: list[dict[str, Any]] | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Protect an environment for a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, name).

        Returns:
            Response: A wrapper containing the original response and an Environment model.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "name": name,
                "deploy_access_levels": deploy_access_levels,
                "approval_rules": approval_rules,
                "data": data,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(project.project_id)}/protected_environments",
                headers=self.headers,
                json=project.data,
            )
            response.raise_for_status()
            parsed_data = Environment(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def update_protected_environment(
        self,
        *,
        project_id: int | str | None = None,
        name: str | None = None,
        deploy_access_levels: list[dict[str, Any]] | None = None,
        approval_rules: list[dict[str, Any]] | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Update a protected environment for a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, name).

        Returns:
            Response: A wrapper containing the original response and an Environment model.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "name": name,
                "deploy_access_levels": deploy_access_levels,
                "approval_rules": approval_rules,
                "data": data,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None:
            raise MissingParameterError
        try:
            response = self._session.put(
                url=f"{self.url}/projects/{segment(project.project_id)}/protected_environments/{segment(project.name)}",
                headers=self.headers,
                json=project.data,
            )
            response.raise_for_status()
            parsed_data = Environment(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def unprotect_environment(
        self,
        *,
        project_id: int | str | None = None,
        name: str | None = None,
    ) -> Response:
        """
        Unprotect an environment for a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, name).

        Returns:
            Response: A wrapper containing the original response (no data for successful deletion).

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "name": name,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None:
            raise MissingParameterError
        try:
            response = self._session.delete(
                url=f"{self.url}/projects/{segment(project.project_id)}/protected_environments/{segment(project.name)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_releases(
        self,
        *,
        project_id: int | str | None = None,
        order_by: str | None = None,
        sort: str | None = None,
        include_html_description: bool | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Get information about releases in a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id).

        Returns:
            Response: A wrapper containing the original response and a list of Release models.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "order_by": order_by,
                "sort": sort,
                "include_html_description": include_html_description,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
            }.items()
            if v is not None
        }
        release = ReleaseModel(**kwargs)
        if release.project_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/projects/{segment(release.project_id)}/releases",
                model=release,
                id_field="project_id",
                id_value=release.project_id,
                filters={
                    "include_html_description": release.include_html_description,
                    "order_by": release.order_by,
                    "sort": release.sort,
                },
            )
            parsed_data = [Release(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_latest_release(
        self,
        *,
        project_id: int | str | None = None,
    ) -> Response:
        """
        Get information about the latest release in a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id).

        Returns:
            Response: A wrapper containing the original response and a Release model.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
            }.items()
            if v is not None
        }
        release = ReleaseModel(**kwargs)
        if release.project_id is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(release.project_id)}/releases/permalink/latest",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Release(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_latest_release_evidence(
        self,
        *,
        project_id: int | str | None = None,
    ) -> Response:
        """
        Get evidence for the latest release in a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id).

        Returns:
            Response: A wrapper containing the original response and the raw evidence data.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
            }.items()
            if v is not None
        }
        release = ReleaseModel(**kwargs)
        if release.project_id is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(release.project_id)}/releases/permalink/latest/evidence",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = response.json()
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_latest_release_asset(
        self,
        *,
        project_id: int | str | None = None,
        direct_asset_path: str | None = None,
    ) -> Response:
        """
        Get the asset for the latest release in a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, direct_asset_path).

        Returns:
            Response: A wrapper containing the original response and the raw asset data.

        Raises:
            MissingParameterError: If the project_id or direct_asset_path is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "direct_asset_path": direct_asset_path,
            }.items()
            if v is not None
        }
        release = ReleaseModel(**kwargs)
        if release.project_id is None or release.direct_asset_path is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(release.project_id)}/releases/permalink/latest/downloads/{segments(release.direct_asset_path)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = response.content
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def download_release_asset(
        self,
        *,
        project_id: int | str | None = None,
        tag_name: str | None = None,
        direct_asset_path: str | None = None,
    ) -> Response:
        """
        Download an asset of a project's release.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, tag_name, direct_asset_path).

        Returns:
            Response: A wrapper containing the original response and the raw asset data.

        Raises:
            MissingParameterError: If the project_id, tag_name, or direct_asset_path is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "tag_name": tag_name,
                "direct_asset_path": direct_asset_path,
            }.items()
            if v is not None
        }
        release = ReleaseModel(**kwargs)
        if (
            release.project_id is None
            or release.tag_name is None
            or release.direct_asset_path is None
        ):
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(release.project_id)}/releases/{segment(release.tag_name)}/downloads/{segments(release.direct_asset_path)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = response.content
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def create_release(
        self,
        *,
        project_id: int | str | None = None,
        tag_name: str | None = None,
        description: str | None = None,
        tag_message: str | None = None,
        ref: str | None = None,
        name: str | None = None,
        milestones: str | None = None,
        released_at: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Create a new release in a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, tag_name).

        Returns:
            Response: A wrapper containing the original response and a Release model.

        Raises:
            MissingParameterError: If the project_id or tag_name is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "tag_name": tag_name,
                "description": description,
                "tag_message": tag_message,
                "ref": ref,
                "name": name,
                "milestones": milestones,
                "released_at": released_at,
                "data": data,
            }.items()
            if v is not None
        }
        release = ReleaseModel(**kwargs)
        if release.project_id is None or release.tag_name is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(release.project_id)}/releases",
                json=release.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Release(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def create_release_evidence(
        self,
        *,
        project_id: int | str | None = None,
        tag_name: str | None = None,
    ) -> Response:
        """
        Create evidence for a release in a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, tag_name).

        Returns:
            Response: A wrapper containing the original response (no data for successful operation).

        Raises:
            MissingParameterError: If the project_id or tag_name is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "tag_name": tag_name,
            }.items()
            if v is not None
        }
        release = ReleaseModel(**kwargs)
        if release.project_id is None or release.tag_name is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(release.project_id)}/releases/{segment(release.tag_name)}/evidence",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def update_release(
        self,
        *,
        project_id: int | str | None = None,
        tag_name: str | None = None,
        description: str | None = None,
        name: str | None = None,
        milestones: str | None = None,
        released_at: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Update information about a release in a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, tag_name).

        Returns:
            Response: A wrapper containing the original response and a Release model.

        Raises:
            MissingParameterError: If the project_id or tag_name is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "tag_name": tag_name,
                "description": description,
                "name": name,
                "milestones": milestones,
                "released_at": released_at,
                "data": data,
            }.items()
            if v is not None
        }
        release = ReleaseModel(**kwargs)
        if release.project_id is None or release.tag_name is None:
            raise MissingParameterError
        try:
            response = self._session.put(
                url=f"{self.url}/projects/{segment(release.project_id)}/releases/{segment(release.tag_name)}",
                json=release.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Release(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_release(
        self,
        *,
        project_id: int | str | None = None,
        tag_name: str | None = None,
    ) -> Response:
        """
        Delete a release in a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, tag_name).

        Returns:
            Response: A wrapper containing the original response (no data for successful deletion).

        Raises:
            MissingParameterError: If the project_id or tag_name is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "tag_name": tag_name,
            }.items()
            if v is not None
        }
        release = ReleaseModel(**kwargs)
        if release.project_id is None or release.tag_name is None:
            raise MissingParameterError
        try:
            response = self._session.delete(
                url=f"{self.url}/projects/{segment(release.project_id)}/releases/{segment(release.tag_name)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e
