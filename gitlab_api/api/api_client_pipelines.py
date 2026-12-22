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
    JobModel,
    PipelineModel,
    ProjectModel,
    RunnerModel,
)
from gitlab_api.gitlab_response_models import (
    Job,
    Pipeline,
    PipelineSchedule,
    PipelineVariable,
    Response,
    Runner,
)

T = TypeVar("T")

from gitlab_api.api.api_client_base import GitLabApiBase, segment


class GitLabApiPipelines(GitLabApiBase):
    def get_pipeline_jobs(
        self,
        *,
        project_id: int | str | None = None,
        pipeline_id: int | str | None = None,
        scope: list[str] | str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
        include_retried: bool | None = None,
    ) -> Response:
        """
        Get jobs associated with a specific pipeline within a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, pipeline_id).

        Returns:
            Response: A wrapper containing the original response and a list of Job models.

        Raises:
            MissingParameterError: If the project_id or pipeline_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "pipeline_id": pipeline_id,
                "scope": scope,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
                "include_retried": include_retried,
            }.items()
            if v is not None
        }
        job = JobModel(**kwargs)
        if job.project_id is None or job.pipeline_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/projects/{segment(job.project_id)}/pipelines/{segment(job.pipeline_id)}/jobs",
                model=job,
                id_field="project_id",
                id_value=job.project_id,
                filters={"scope[]": job.scope, "include_retried": job.include_retried},
            )
            parsed_data = [Job(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_pipelines(
        self,
        *,
        project_id: int | str | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        status: str | None = None,
        ref: str | None = None,
    ) -> Response:
        """
        Get information about pipelines for a specific project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id).

        Returns:
            Response: A wrapper containing the original response and a list of Pipeline models.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "status": status,
                "ref": ref,
            }.items()
            if v is not None
        }
        pipeline = PipelineModel(**kwargs)
        if pipeline.project_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/projects/{segment(pipeline.project_id)}/pipelines",
                model=pipeline,
                id_field="project_id",
                id_value=pipeline.project_id,
            )
            parsed_data = [Pipeline(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_pipeline(
        self,
        *,
        project_id: int | str | None = None,
        pipeline_id: int | str | None = None,
    ) -> Response:
        """
        Get information about a specific pipeline in a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, pipeline_id).

        Returns:
            Response: A wrapper containing the original response and a Pipeline model.

        Raises:
            MissingParameterError: If the project_id or pipeline_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "pipeline_id": pipeline_id,
            }.items()
            if v is not None
        }
        pipeline = PipelineModel(**kwargs)
        if pipeline.project_id is None or pipeline.pipeline_id is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(pipeline.project_id)}/pipelines/{segment(pipeline.pipeline_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Pipeline(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def run_pipeline(
        self,
        *,
        project_id: int | str | None = None,
        ref: str | None = None,
        variables: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Run a pipeline for a specific project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, ref).

        Returns:
            Response: A wrapper containing the original response and a Pipeline model.

        Raises:
            MissingParameterError: If the project_id or ref is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "ref": ref,
                "variables": variables,
                "data": data,
            }.items()
            if v is not None
        }
        pipeline = PipelineModel(**kwargs)
        if pipeline.project_id is None or pipeline.ref is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(pipeline.project_id)}/pipeline",
                headers=self.headers,
                json=pipeline.data,
            )
            response.raise_for_status()
            parsed_data = Pipeline(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_pipeline_schedules(
        self,
        *,
        project_id: int | str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Get pipeline schedules for a specific project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id).

        Returns:
            Response: A wrapper containing the original response and a list of PipelineSchedule models.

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
                endpoint="/projects/{id}/pipeline_schedules",
                model=project,
                id_field="project_id",
                id_value=project.project_id,
            )
            parsed_data = [PipelineSchedule(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_pipeline_schedule(
        self,
        *,
        project_id: int | str | None = None,
        pipeline_schedule_id: int | str | None = None,
    ) -> Response:
        """
        Get information about a specific pipeline schedule in a project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, pipeline_schedule_id).

        Returns:
            Response: A wrapper containing the original response and a PipelineSchedule model.

        Raises:
            MissingParameterError: If the project_id or pipeline_schedule_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "pipeline_schedule_id": pipeline_schedule_id,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.pipeline_schedule_id is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/projects/{segment(project.project_id)}/pipeline_schedules/{segment(project.pipeline_schedule_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = PipelineSchedule(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_pipelines_triggered_from_schedule(
        self,
        *,
        project_id: int | str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
        sort: str | None = None,
        pipeline_schedule_id: int | str | None = None,
    ) -> Response:
        """
        Get pipelines triggered from a specific pipeline schedule.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, pipeline_schedule_id).

        Returns:
            Response: A wrapper containing the original response and a list of Pipeline models.

        Raises:
            MissingParameterError: If the project_id or pipeline_schedule_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
                "sort": sort,
                "pipeline_schedule_id": pipeline_schedule_id,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.pipeline_schedule_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/projects/{segment(project.project_id)}/pipeline_schedules/{segment(project.pipeline_schedule_id)}/pipelines",
                model=project,
                id_field="project_id",
                id_value=project.project_id,
            )
            parsed_data = [Pipeline(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def create_pipeline_schedule(
        self,
        *,
        project_id: int | str | None = None,
        description: str | None = None,
        cron: str | None = None,
        cron_timezone: str | None = None,
        ref: str | None = None,
        active: bool | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Create a pipeline schedule for a specific project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id).

        Returns:
            Response: A wrapper containing the original response and a PipelineSchedule model.

        Raises:
            MissingParameterError: If the project_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "description": description,
                "cron": cron,
                "cron_timezone": cron_timezone,
                "ref": ref,
                "active": active,
                "data": data,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(project.project_id)}/pipeline_schedules",
                json=project.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = PipelineSchedule(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def edit_pipeline_schedule(
        self,
        *,
        project_id: int | str | None = None,
        description: str | None = None,
        pipeline_schedule_id: int | str | None = None,
        cron: str | None = None,
        cron_timezone: str | None = None,
        ref: str | None = None,
        active: bool | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Edit a pipeline schedule for a specific project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, pipeline_schedule_id).

        Returns:
            Response: A wrapper containing the original response and a PipelineSchedule model.

        Raises:
            MissingParameterError: If the project_id or pipeline_schedule_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "description": description,
                "pipeline_schedule_id": pipeline_schedule_id,
                "cron": cron,
                "cron_timezone": cron_timezone,
                "ref": ref,
                "active": active,
                "data": data,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.pipeline_schedule_id is None:
            raise MissingParameterError
        try:
            response = self._session.put(
                url=f"{self.url}/projects/{segment(project.project_id)}/pipeline_schedules/{segment(project.pipeline_schedule_id)}",
                json=project.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = PipelineSchedule(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def take_pipeline_schedule_ownership(
        self,
        *,
        project_id: int | str | None = None,
        pipeline_schedule_id: int | str | None = None,
    ) -> Response:
        """
        Take ownership of a pipeline schedule for a specific project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, pipeline_schedule_id).

        Returns:
            Response: A wrapper containing the original response and a PipelineSchedule model.

        Raises:
            MissingParameterError: If the project_id or pipeline_schedule_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "pipeline_schedule_id": pipeline_schedule_id,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.pipeline_schedule_id is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(project.project_id)}/pipeline_schedules/{segment(project.pipeline_schedule_id)}/take_ownership",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = PipelineSchedule(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_pipeline_schedule(
        self,
        *,
        project_id: int | str | None = None,
        pipeline_schedule_id: int | str | None = None,
    ) -> Response:
        """
        Delete a pipeline schedule for a specific project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, pipeline_schedule_id).

        Returns:
            Response: A wrapper containing the original response (no data for successful deletion).

        Raises:
            MissingParameterError: If the project_id or pipeline_schedule_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "pipeline_schedule_id": pipeline_schedule_id,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.pipeline_schedule_id is None:
            raise MissingParameterError
        try:
            response = self._session.delete(
                url=f"{self.url}/projects/{segment(project.project_id)}/pipeline_schedules/{segment(project.pipeline_schedule_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def run_pipeline_schedule(
        self,
        *,
        project_id: int | str | None = None,
        pipeline_schedule_id: int | str | None = None,
    ) -> Response:
        """
        Run a pipeline schedule for a specific project.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, pipeline_schedule_id).

        Returns:
            Response: A wrapper containing the original response (no data for successful operation).

        Raises:
            MissingParameterError: If the project_id or pipeline_schedule_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "pipeline_schedule_id": pipeline_schedule_id,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.pipeline_schedule_id is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(project.project_id)}/pipeline_schedules/{segment(project.pipeline_schedule_id)}/play",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def create_pipeline_schedule_variable(
        self,
        *,
        project_id: int | str | None = None,
        pipeline_schedule_id: int | str | None = None,
        key: str | None = None,
        value: str | None = None,
        variable_type: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Create a variable for a pipeline schedule.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, pipeline_schedule_id, key).

        Returns:
            Response: A wrapper containing the original response and a PipelineVariable model.

        Raises:
            MissingParameterError: If the project_id or pipeline_schedule_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "pipeline_schedule_id": pipeline_schedule_id,
                "key": key,
                "value": value,
                "variable_type": variable_type,
                "data": data,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if project.project_id is None or project.pipeline_schedule_id is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/projects/{segment(project.project_id)}/pipeline_schedules/{segment(project.pipeline_schedule_id)}/variables",
                json=project.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = PipelineVariable(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_pipeline_schedule_variable(
        self,
        *,
        project_id: int | str | None = None,
        pipeline_schedule_id: int | str | None = None,
        key: str | None = None,
    ) -> Response:
        """
        Delete a variable from a pipeline schedule.

        Args:
            **kwargs: Additional parameters for the request (e.g., project_id, pipeline_schedule_id, key).

        Returns:
            Response: A wrapper containing the original response (no data for successful deletion).

        Raises:
            MissingParameterError: If the project_id, pipeline_schedule_id, or key is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "pipeline_schedule_id": pipeline_schedule_id,
                "key": key,
            }.items()
            if v is not None
        }
        project = ProjectModel(**kwargs)
        if (
            project.project_id is None
            or project.pipeline_schedule_id is None
            or project.key is None
        ):
            raise MissingParameterError
        try:
            response = self._session.delete(
                url=f"{self.url}/projects/{segment(project.project_id)}/pipeline_schedules/{segment(project.pipeline_schedule_id)}/variables/{segment(project.key)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_runners(
        self,
        *,
        paused: bool | None = None,
        tag_list: list[str] | None = None,
        status: str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Get information about runners.

        Args:
            **kwargs: Additional parameters for the request (e.g., scope, status).

        Returns:
            Response: A wrapper containing the original response and a list of Runner models.

        Raises:
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "paused": paused,
                "tag_list": tag_list,
                "status": status,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
            }.items()
            if v is not None
        }
        runner = RunnerModel(**kwargs)
        try:
            response, data = self._fetch_all_pages(
                endpoint="/runners",
                model=runner,
                id_field=None,
                id_value=None,
            )
            parsed_data = [Runner(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_runner(
        self,
        *,
        runner_id: str | int | None = None,
    ) -> Response:
        """
        Get information about a specific runner.

        Args:
            **kwargs: Additional parameters for the request (e.g., runner_id).

        Returns:
            Response: A wrapper containing the original response and a Runner model.

        Raises:
            MissingParameterError: If the runner_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "runner_id": runner_id,
            }.items()
            if v is not None
        }
        runner = RunnerModel(**kwargs)
        if runner.runner_id is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/runners/{segment(runner.runner_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Runner(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def update_runner_details(
        self,
        *,
        runner_id: str | int | None = None,
        description: str | None = None,
        active: bool | None = None,
        paused: bool | None = None,
        tag_list: list[str] | None = None,
        run_untagged: bool | None = None,
        locked: bool | None = None,
        access_level: str | None = None,
        maintenance_note: str | None = None,
        maximum_timeout: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Update details for a specific runner.

        Args:
            **kwargs: Additional parameters for the request (e.g., runner_id).

        Returns:
            Response: A wrapper containing the original response and a Runner model.

        Raises:
            MissingParameterError: If the runner_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "runner_id": runner_id,
                "description": description,
                "active": active,
                "paused": paused,
                "tag_list": tag_list,
                "run_untagged": run_untagged,
                "locked": locked,
                "access_level": access_level,
                "maintenance_note": maintenance_note,
                "maximum_timeout": maximum_timeout,
                "data": data,
            }.items()
            if v is not None
        }
        runner = RunnerModel(**kwargs)
        if runner.runner_id is None:
            raise MissingParameterError
        try:
            response = self._session.put(
                url=f"{self.url}/runners/{segment(runner.runner_id)}",
                headers=self.headers,
                json=runner.data,
            )
            response.raise_for_status()
            parsed_data = Runner(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def pause_runner(
        self,
        *,
        runner_id: str | int | None = None,
        description: str | None = None,
        active: bool | None = None,
        paused: bool | None = None,
        tag_list: list[str] | None = None,
        run_untagged: bool | None = None,
        locked: bool | None = None,
        access_level: str | None = None,
        maintenance_note: str | None = None,
        maximum_timeout: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Pause or unpause a specific runner.

        Args:
            **kwargs: Additional parameters for the request (e.g., runner_id, active).

        Returns:
            Response: A wrapper containing the original response and a Runner model.

        Raises:
            MissingParameterError: If the runner_id or active status is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "runner_id": runner_id,
                "description": description,
                "active": active,
                "paused": paused,
                "tag_list": tag_list,
                "run_untagged": run_untagged,
                "locked": locked,
                "access_level": access_level,
                "maintenance_note": maintenance_note,
                "maximum_timeout": maximum_timeout,
                "data": data,
            }.items()
            if v is not None
        }
        runner = RunnerModel(**kwargs)
        if runner.runner_id is None or runner.active is None:
            raise MissingParameterError
        try:
            response = self._session.put(
                url=f"{self.url}/runners/{segment(runner.runner_id)}",
                headers=self.headers,
                json=runner.data,
            )
            response.raise_for_status()
            parsed_data = Runner(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_runner_jobs(
        self,
        *,
        runner_id: str | int | None = None,
        status: str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Get jobs for a specific runner.

        Args:
            **kwargs: Additional parameters for the request (e.g., runner_id).

        Returns:
            Response: A wrapper containing the original response and a list of Job models.

        Raises:
            MissingParameterError: If the runner_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "runner_id": runner_id,
                "status": status,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
            }.items()
            if v is not None
        }
        runner = RunnerModel(**kwargs)
        if runner.runner_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/runners/{segment(runner.runner_id)}/jobs",
                model=runner,
                id_field="runner_id",
                id_value=runner.runner_id,
            )
            parsed_data = [Job(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_group_runners(
        self,
        *,
        paused: bool | None = None,
        tag_list: list[str] | None = None,
        group_id: int | str | None = None,
        status: str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Get information about runners in a group.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a list of Runner models.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "paused": paused,
                "tag_list": tag_list,
                "group_id": group_id,
                "status": status,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
            }.items()
            if v is not None
        }
        runner = RunnerModel(**kwargs)
        if runner.group_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/groups/{segment(runner.group_id)}/runners",
                model=runner,
                id_field="group_id",
                id_value=runner.group_id,
            )
            parsed_data = [Runner(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def register_new_runner(
        self,
        *,
        description: str | None = None,
        active: bool | None = None,
        paused: bool | None = None,
        tag_list: list[str] | None = None,
        run_untagged: bool | None = None,
        locked: bool | None = None,
        access_level: str | None = None,
        maintenance_note: str | None = None,
        info: str | None = None,
        token: str | None = None,
        maximum_timeout: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Register a new runner.

        Args:
            **kwargs: Additional parameters for the request (e.g., token).

        Returns:
            Response: A wrapper containing the original response and a Runner model.

        Raises:
            MissingParameterError: If the token is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "description": description,
                "active": active,
                "paused": paused,
                "tag_list": tag_list,
                "run_untagged": run_untagged,
                "locked": locked,
                "access_level": access_level,
                "maintenance_note": maintenance_note,
                "info": info,
                "token": token,
                "maximum_timeout": maximum_timeout,
                "data": data,
            }.items()
            if v is not None
        }
        runner = RunnerModel(**kwargs)
        if runner.token is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/runners",
                headers=self.headers,
                json=runner.data,
            )
            response.raise_for_status()
            parsed_data = Runner(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_runner(
        self,
        *,
        runner_id: int | str | None = None,
        token: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Delete a runner.

        Args:
            **kwargs: Additional parameters for the request (e.g., runner_id, token).

        Returns:
            Response: A wrapper containing the original response (no data for successful deletion).

        Raises:
            MissingParameterError: If the runner_id or token is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "runner_id": runner_id,
                "token": token,
                "data": data,
            }.items()
            if v is not None
        }
        runner = RunnerModel(**kwargs)
        if runner.runner_id is None and runner.token is None:
            raise MissingParameterError
        try:
            if runner.runner_id:
                response = self._session.delete(
                    url=f"{self.url}/runners/{segment(runner.runner_id)}",
                    headers=self.headers,
                )
            else:
                response = self._session.delete(
                    url=f"{self.url}/runners",
                    headers=self.headers,
                    json=runner.data,
                )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def verify_runner_authentication(
        self,
        *,
        info: str | None = None,
        token: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Verify runner authentication.

        Args:
            **kwargs: Additional parameters for the request (e.g., token).

        Returns:
            Response: A wrapper containing the original response (no data for successful operation).

        Raises:
            MissingParameterError: If the token is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "info": info,
                "token": token,
                "data": data,
            }.items()
            if v is not None
        }
        runner = RunnerModel(**kwargs)
        if runner.token is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/runners/verify",
                headers=self.headers,
                json=runner.data,
            )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def reset_gitlab_runner_token(self) -> Response:
        """
        Reset GitLab runner registration token.

        Returns:
            Response: A wrapper containing the original response and the raw token data.

        Raises:
            ParameterError: If invalid parameters are provided.
        """
        try:
            response = self._session.post(
                url=f"{self.url}/runners/reset_registration_token",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = response.json()
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def reset_group_runner_token(
        self,
        *,
        group_id: int | str | None = None,
    ) -> Response:
        """
        Reset registration token for a group's runner.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and the raw token data.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
            }.items()
            if v is not None
        }
        runner = RunnerModel(**kwargs)
        if runner.group_id is None:
            raise MissingParameterError
        try:
            response = self._session.post(
                url=f"{self.url}/groups/{segment(runner.group_id)}/runners/reset_registration_token",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = response.json()
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e
