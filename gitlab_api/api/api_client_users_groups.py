#!/usr/bin/python

import logging
import re
from enum import StrEnum
from typing import Any, TypeVar

import requests
from pydantic import ValidationError

logger = logging.getLogger(__name__)

from scion_sdk.exceptions import (
    MissingParameterError,
    ParameterError,
    RefusalError,
)
from scion_sdk.mcp.destructive import destructive_operation

from gitlab_api.gitlab_input_models import (
    DeployTokenModel,
    GroupModel,
    MembersModel,
    MergeRequestRuleSettingsModel,
    NamespaceModel,
    ReleaseModel,
    UserModel,
)
from gitlab_api.gitlab_response_models import (
    CreatedDeployToken,
    DeployToken,
    FederatedEnsureResult,
    Group,
    Identity,
    MemberSetResult,
    Membership,
    MergeRequestRuleSettings,
    Namespace,
    Release,
    Response,
    User,
    UserLookup,
    UserStateResult,
)

T = TypeVar("T")

from gitlab_api.api.api_client_base import GitLabApiBase, segment


class UserLookupRefusal(StrEnum):
    """The stable refusal codes the user lookup serves (R009.1)."""

    AMBIGUOUS = "USER_LOOKUP_AMBIGUOUS"
    TOO_BROAD = "USER_LOOKUP_TOO_BROAD"


#: Every page of a user lookup asks GitLab for this many users
#: (CONN-GITLAB-API-R009.1.2): the largest page, so the lookup follows the
#: fewest pages it can, without a page-size shortcut.
USER_LOOKUP_PAGE_SIZE = 100

#: The hard cap of a user lookup (CONN-GITLAB-API-R009.1.3): a lookup that
#: still holds a next page after this many pages refuses instead of
#: answering a truncated set.
USER_LOOKUP_MAX_PAGES = 10


class GitLabApiUsersGroups(GitLabApiBase):
    def get_group_deploy_tokens(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        token: str | None = None,
        name: str | None = None,
        expires_at: str | None = None,
        username: str | None = None,
        scopes: str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Get deploy tokens for a specific group.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a list of DeployToken models.

        Raises:
            ParameterError: If invalid parameters are provided.
            MissingParameterError: If required parameters are missing.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "token": token,
                "name": name,
                "expires_at": expires_at,
                "username": username,
                "scopes": scopes,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
            }.items()
            if v is not None
        }
        deploy_token = DeployTokenModel(**kwargs)
        if deploy_token.group_id is None:
            raise MissingParameterError("group_id is required")
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/groups/{segment(deploy_token.group_id)}/deploy_tokens",
                model=deploy_token,
                id_field="group_id",
                id_value=deploy_token.group_id,
            )
            parsed_data = [DeployToken(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e
        except requests.RequestException as e:
            raise ParameterError(
                f"Failed to get group deploy tokens: {type(e).__name__}"
            ) from e

    def get_group_deploy_token(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        deploy_token_id: int | str | None = None,
        token: str | None = None,
        name: str | None = None,
        expires_at: str | None = None,
        username: str | None = None,
        scopes: str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Get a specific deploy token for a group.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id, deploy_token_id).

        Returns:
            Response: A wrapper containing the original response and a DeployToken model.

        Raises:
            ParameterError: If invalid parameters are provided.
            MissingParameterError: If required parameters are missing.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "deploy_token_id": deploy_token_id,
                "token": token,
                "name": name,
                "expires_at": expires_at,
                "username": username,
                "scopes": scopes,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
            }.items()
            if v is not None
        }
        deploy_token = DeployTokenModel(**kwargs)
        if deploy_token.group_id is None or deploy_token.deploy_token_id is None:
            raise MissingParameterError("group_id and deploy_token_id are required")
        try:
            response = self._session.get(
                url=f"{self.url}/groups/{segment(deploy_token.group_id)}/deploy_tokens/{segment(deploy_token.deploy_token_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = DeployToken(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e
        except requests.RequestException as e:
            raise ParameterError(
                f"Failed to get group deploy token: {type(e).__name__}"
            ) from e

    def create_group_deploy_token(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        token: str | None = None,
        name: str | None = None,
        expires_at: str | None = None,
        username: str | None = None,
        scopes: str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Create a deploy token for a group.

        Returns a secret: the new token string is returned once, at creation, and never
        by any read call. Store it now.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id, name, scopes).

        Returns:
            Response: A wrapper containing the original response and a DeployToken model.

        Raises:
            ParameterError: If invalid parameters are provided.
            MissingParameterError: If required parameters are missing.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "token": token,
                "name": name,
                "expires_at": expires_at,
                "username": username,
                "scopes": scopes,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
            }.items()
            if v is not None
        }
        deploy_token = DeployTokenModel(**kwargs)
        if (
            deploy_token.group_id is None
            or deploy_token.name is None
            or deploy_token.scopes is None
        ):
            raise MissingParameterError("group_id, name, and scopes are required")
        try:
            response = self._session.post(
                url=f"{self.url}/groups/{segment(deploy_token.group_id)}/deploy_tokens",
                headers=self.headers,
                json=deploy_token.model_dump(exclude_none=True),
            )
            response.raise_for_status()
            parsed_data = CreatedDeployToken(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e
        except requests.RequestException as e:
            raise ParameterError(
                f"Failed to create group deploy token: {type(e).__name__}"
            ) from e

    def delete_group_deploy_token(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        deploy_token_id: int | str | None = None,
        token: str | None = None,
        name: str | None = None,
        expires_at: str | None = None,
        username: str | None = None,
        scopes: str | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> Response:
        """
        Delete a deploy token for a group.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id, deploy_token_id).

        Returns:
            Response: A wrapper containing the original response (no data for successful deletion).

        Raises:
            ParameterError: If invalid parameters are provided.
            MissingParameterError: If required parameters are missing.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "deploy_token_id": deploy_token_id,
                "token": token,
                "name": name,
                "expires_at": expires_at,
                "username": username,
                "scopes": scopes,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
            }.items()
            if v is not None
        }
        deploy_token = DeployTokenModel(**kwargs)
        if deploy_token.group_id is None or deploy_token.deploy_token_id is None:
            raise MissingParameterError("group_id and deploy_token_id are required")
        try:
            response = self._session.delete(
                url=f"{self.url}/groups/{segment(deploy_token.group_id)}/deploy_tokens/{segment(deploy_token.deploy_token_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e
        except requests.RequestException as e:
            raise ParameterError(
                f"Failed to delete group deploy token: {type(e).__name__}"
            ) from e

    def get_groups(
        self,
        *,
        group_id: int | str | None = None,
        name: str | None = None,
        path: str | None = None,
        auto_devops_enabled: bool | None = None,
        avatar: Any = None,
        default_branch: str | None = None,
        default_branch_protection: int | None = None,
        default_branch_protection_defaults: dict[str, Any] | None = None,
        description: str | None = None,
        enabled_git_access_protocol: str | None = None,
        emails_enabled: bool | None = None,
        lfs_enabled: bool | None = None,
        mentions_disabled: bool | None = None,
        prevent_sharing_groups_outside_hierarchy: bool | None = None,
        project_creation_level: str | None = None,
        request_access_enabled: bool | None = None,
        require_two_factor_authentication: bool | None = None,
        shared_runners_setting: str | None = None,
        share_with_group_lock: bool | None = None,
        subgroup_creation_level: str | None = None,
        two_factor_grace_period: int | None = None,
        visibility: str | None = None,
        extra_shared_runners_minutes_limit: int | None = None,
        file_template_project_id: int | str | None = None,
        membership_lock: bool | None = None,
        prevent_forking_outside_group: bool | None = None,
        shared_runners_minutes_limit: int | None = None,
        unique_project_download_limit: int | None = None,
        unique_project_download_limit_interval_in_seconds: int | None = None,
        unique_project_download_limit_allowlist: list[str] | None = None,
        unique_project_download_limit_alertlist: list[int] | None = None,
        auto_ban_user_on_excessive_projects_download: bool | None = None,
        ip_restriction_ranges: str | None = None,
        allowed_email_domains_list: str | None = None,
        wiki_access_level: str | None = None,
        math_rendering_limits_enabled: bool | None = None,
        lock_math_rendering_limits_enabled: bool | None = None,
        duo_features_enabled: bool | None = None,
        lock_duo_features_enabled: bool | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        argument: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get a list of groups.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a list of Group models.

        Raises:
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "name": name,
                "path": path,
                "auto_devops_enabled": auto_devops_enabled,
                "avatar": avatar,
                "default_branch": default_branch,
                "default_branch_protection": default_branch_protection,
                "default_branch_protection_defaults": default_branch_protection_defaults,
                "description": description,
                "enabled_git_access_protocol": enabled_git_access_protocol,
                "emails_enabled": emails_enabled,
                "lfs_enabled": lfs_enabled,
                "mentions_disabled": mentions_disabled,
                "prevent_sharing_groups_outside_hierarchy": prevent_sharing_groups_outside_hierarchy,
                "project_creation_level": project_creation_level,
                "request_access_enabled": request_access_enabled,
                "require_two_factor_authentication": require_two_factor_authentication,
                "shared_runners_setting": shared_runners_setting,
                "share_with_group_lock": share_with_group_lock,
                "subgroup_creation_level": subgroup_creation_level,
                "two_factor_grace_period": two_factor_grace_period,
                "visibility": visibility,
                "extra_shared_runners_minutes_limit": extra_shared_runners_minutes_limit,
                "file_template_project_id": file_template_project_id,
                "membership_lock": membership_lock,
                "prevent_forking_outside_group": prevent_forking_outside_group,
                "shared_runners_minutes_limit": shared_runners_minutes_limit,
                "unique_project_download_limit": unique_project_download_limit,
                "unique_project_download_limit_interval_in_seconds": unique_project_download_limit_interval_in_seconds,
                "unique_project_download_limit_allowlist": unique_project_download_limit_allowlist,
                "unique_project_download_limit_alertlist": unique_project_download_limit_alertlist,
                "auto_ban_user_on_excessive_projects_download": auto_ban_user_on_excessive_projects_download,
                "ip_restriction_ranges": ip_restriction_ranges,
                "allowed_email_domains_list": allowed_email_domains_list,
                "wiki_access_level": wiki_access_level,
                "math_rendering_limits_enabled": math_rendering_limits_enabled,
                "lock_math_rendering_limits_enabled": lock_math_rendering_limits_enabled,
                "duo_features_enabled": duo_features_enabled,
                "lock_duo_features_enabled": lock_duo_features_enabled,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "argument": argument,
                "data": data,
            }.items()
            if v is not None
        }
        group = GroupModel(**kwargs)
        try:
            response, data = self._fetch_all_pages(
                endpoint="/groups",
                model=group,
                id_field=None,
                id_value=None,
            )
            parsed_data = [Group(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_group(
        self,
        *,
        group_id: int | str | None = None,
        name: str | None = None,
        path: str | None = None,
        auto_devops_enabled: bool | None = None,
        avatar: Any = None,
        default_branch: str | None = None,
        default_branch_protection: int | None = None,
        default_branch_protection_defaults: dict[str, Any] | None = None,
        description: str | None = None,
        enabled_git_access_protocol: str | None = None,
        emails_enabled: bool | None = None,
        lfs_enabled: bool | None = None,
        mentions_disabled: bool | None = None,
        prevent_sharing_groups_outside_hierarchy: bool | None = None,
        project_creation_level: str | None = None,
        request_access_enabled: bool | None = None,
        require_two_factor_authentication: bool | None = None,
        shared_runners_setting: str | None = None,
        share_with_group_lock: bool | None = None,
        subgroup_creation_level: str | None = None,
        two_factor_grace_period: int | None = None,
        visibility: str | None = None,
        extra_shared_runners_minutes_limit: int | None = None,
        file_template_project_id: int | str | None = None,
        membership_lock: bool | None = None,
        prevent_forking_outside_group: bool | None = None,
        shared_runners_minutes_limit: int | None = None,
        unique_project_download_limit: int | None = None,
        unique_project_download_limit_interval_in_seconds: int | None = None,
        unique_project_download_limit_allowlist: list[str] | None = None,
        unique_project_download_limit_alertlist: list[int] | None = None,
        auto_ban_user_on_excessive_projects_download: bool | None = None,
        ip_restriction_ranges: str | None = None,
        allowed_email_domains_list: str | None = None,
        wiki_access_level: str | None = None,
        math_rendering_limits_enabled: bool | None = None,
        lock_math_rendering_limits_enabled: bool | None = None,
        duo_features_enabled: bool | None = None,
        lock_duo_features_enabled: bool | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        argument: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get details of a specific group.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a Group model.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "name": name,
                "path": path,
                "auto_devops_enabled": auto_devops_enabled,
                "avatar": avatar,
                "default_branch": default_branch,
                "default_branch_protection": default_branch_protection,
                "default_branch_protection_defaults": default_branch_protection_defaults,
                "description": description,
                "enabled_git_access_protocol": enabled_git_access_protocol,
                "emails_enabled": emails_enabled,
                "lfs_enabled": lfs_enabled,
                "mentions_disabled": mentions_disabled,
                "prevent_sharing_groups_outside_hierarchy": prevent_sharing_groups_outside_hierarchy,
                "project_creation_level": project_creation_level,
                "request_access_enabled": request_access_enabled,
                "require_two_factor_authentication": require_two_factor_authentication,
                "shared_runners_setting": shared_runners_setting,
                "share_with_group_lock": share_with_group_lock,
                "subgroup_creation_level": subgroup_creation_level,
                "two_factor_grace_period": two_factor_grace_period,
                "visibility": visibility,
                "extra_shared_runners_minutes_limit": extra_shared_runners_minutes_limit,
                "file_template_project_id": file_template_project_id,
                "membership_lock": membership_lock,
                "prevent_forking_outside_group": prevent_forking_outside_group,
                "shared_runners_minutes_limit": shared_runners_minutes_limit,
                "unique_project_download_limit": unique_project_download_limit,
                "unique_project_download_limit_interval_in_seconds": unique_project_download_limit_interval_in_seconds,
                "unique_project_download_limit_allowlist": unique_project_download_limit_allowlist,
                "unique_project_download_limit_alertlist": unique_project_download_limit_alertlist,
                "auto_ban_user_on_excessive_projects_download": auto_ban_user_on_excessive_projects_download,
                "ip_restriction_ranges": ip_restriction_ranges,
                "allowed_email_domains_list": allowed_email_domains_list,
                "wiki_access_level": wiki_access_level,
                "math_rendering_limits_enabled": math_rendering_limits_enabled,
                "lock_math_rendering_limits_enabled": lock_math_rendering_limits_enabled,
                "duo_features_enabled": duo_features_enabled,
                "lock_duo_features_enabled": lock_duo_features_enabled,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "argument": argument,
                "data": data,
            }.items()
            if v is not None
        }
        group = GroupModel(**kwargs)
        if group.group_id is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/groups/{segment(group.group_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Group(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def edit_group(
        self,
        *,
        group_id: int | str | None = None,
        name: str | None = None,
        path: str | None = None,
        auto_devops_enabled: bool | None = None,
        avatar: Any = None,
        default_branch: str | None = None,
        default_branch_protection: int | None = None,
        default_branch_protection_defaults: dict[str, Any] | None = None,
        description: str | None = None,
        enabled_git_access_protocol: str | None = None,
        emails_enabled: bool | None = None,
        lfs_enabled: bool | None = None,
        mentions_disabled: bool | None = None,
        prevent_sharing_groups_outside_hierarchy: bool | None = None,
        project_creation_level: str | None = None,
        request_access_enabled: bool | None = None,
        require_two_factor_authentication: bool | None = None,
        shared_runners_setting: str | None = None,
        share_with_group_lock: bool | None = None,
        subgroup_creation_level: str | None = None,
        two_factor_grace_period: int | None = None,
        visibility: str | None = None,
        extra_shared_runners_minutes_limit: int | None = None,
        file_template_project_id: int | str | None = None,
        membership_lock: bool | None = None,
        prevent_forking_outside_group: bool | None = None,
        shared_runners_minutes_limit: int | None = None,
        unique_project_download_limit: int | None = None,
        unique_project_download_limit_interval_in_seconds: int | None = None,
        unique_project_download_limit_allowlist: list[str] | None = None,
        unique_project_download_limit_alertlist: list[int] | None = None,
        auto_ban_user_on_excessive_projects_download: bool | None = None,
        ip_restriction_ranges: str | None = None,
        allowed_email_domains_list: str | None = None,
        wiki_access_level: str | None = None,
        math_rendering_limits_enabled: bool | None = None,
        lock_math_rendering_limits_enabled: bool | None = None,
        duo_features_enabled: bool | None = None,
        lock_duo_features_enabled: bool | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        argument: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Edit a specific group.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a Group model.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "name": name,
                "path": path,
                "auto_devops_enabled": auto_devops_enabled,
                "avatar": avatar,
                "default_branch": default_branch,
                "default_branch_protection": default_branch_protection,
                "default_branch_protection_defaults": default_branch_protection_defaults,
                "description": description,
                "enabled_git_access_protocol": enabled_git_access_protocol,
                "emails_enabled": emails_enabled,
                "lfs_enabled": lfs_enabled,
                "mentions_disabled": mentions_disabled,
                "prevent_sharing_groups_outside_hierarchy": prevent_sharing_groups_outside_hierarchy,
                "project_creation_level": project_creation_level,
                "request_access_enabled": request_access_enabled,
                "require_two_factor_authentication": require_two_factor_authentication,
                "shared_runners_setting": shared_runners_setting,
                "share_with_group_lock": share_with_group_lock,
                "subgroup_creation_level": subgroup_creation_level,
                "two_factor_grace_period": two_factor_grace_period,
                "visibility": visibility,
                "extra_shared_runners_minutes_limit": extra_shared_runners_minutes_limit,
                "file_template_project_id": file_template_project_id,
                "membership_lock": membership_lock,
                "prevent_forking_outside_group": prevent_forking_outside_group,
                "shared_runners_minutes_limit": shared_runners_minutes_limit,
                "unique_project_download_limit": unique_project_download_limit,
                "unique_project_download_limit_interval_in_seconds": unique_project_download_limit_interval_in_seconds,
                "unique_project_download_limit_allowlist": unique_project_download_limit_allowlist,
                "unique_project_download_limit_alertlist": unique_project_download_limit_alertlist,
                "auto_ban_user_on_excessive_projects_download": auto_ban_user_on_excessive_projects_download,
                "ip_restriction_ranges": ip_restriction_ranges,
                "allowed_email_domains_list": allowed_email_domains_list,
                "wiki_access_level": wiki_access_level,
                "math_rendering_limits_enabled": math_rendering_limits_enabled,
                "lock_math_rendering_limits_enabled": lock_math_rendering_limits_enabled,
                "duo_features_enabled": duo_features_enabled,
                "lock_duo_features_enabled": lock_duo_features_enabled,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "argument": argument,
                "data": data,
            }.items()
            if v is not None
        }
        group = GroupModel(**kwargs)
        if group.group_id is None:
            raise MissingParameterError
        try:
            response = self._session.put(
                url=f"{self.url}/groups/{segment(group.group_id)}",
                json=group.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Group(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_group_subgroups(
        self,
        *,
        group_id: int | str | None = None,
        name: str | None = None,
        path: str | None = None,
        auto_devops_enabled: bool | None = None,
        avatar: Any = None,
        default_branch: str | None = None,
        default_branch_protection: int | None = None,
        default_branch_protection_defaults: dict[str, Any] | None = None,
        description: str | None = None,
        enabled_git_access_protocol: str | None = None,
        emails_enabled: bool | None = None,
        lfs_enabled: bool | None = None,
        mentions_disabled: bool | None = None,
        prevent_sharing_groups_outside_hierarchy: bool | None = None,
        project_creation_level: str | None = None,
        request_access_enabled: bool | None = None,
        require_two_factor_authentication: bool | None = None,
        shared_runners_setting: str | None = None,
        share_with_group_lock: bool | None = None,
        subgroup_creation_level: str | None = None,
        two_factor_grace_period: int | None = None,
        visibility: str | None = None,
        extra_shared_runners_minutes_limit: int | None = None,
        file_template_project_id: int | str | None = None,
        membership_lock: bool | None = None,
        prevent_forking_outside_group: bool | None = None,
        shared_runners_minutes_limit: int | None = None,
        unique_project_download_limit: int | None = None,
        unique_project_download_limit_interval_in_seconds: int | None = None,
        unique_project_download_limit_allowlist: list[str] | None = None,
        unique_project_download_limit_alertlist: list[int] | None = None,
        auto_ban_user_on_excessive_projects_download: bool | None = None,
        ip_restriction_ranges: str | None = None,
        allowed_email_domains_list: str | None = None,
        wiki_access_level: str | None = None,
        math_rendering_limits_enabled: bool | None = None,
        lock_math_rendering_limits_enabled: bool | None = None,
        duo_features_enabled: bool | None = None,
        lock_duo_features_enabled: bool | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        argument: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get subgroups of a specific group.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a list of Group models.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "name": name,
                "path": path,
                "auto_devops_enabled": auto_devops_enabled,
                "avatar": avatar,
                "default_branch": default_branch,
                "default_branch_protection": default_branch_protection,
                "default_branch_protection_defaults": default_branch_protection_defaults,
                "description": description,
                "enabled_git_access_protocol": enabled_git_access_protocol,
                "emails_enabled": emails_enabled,
                "lfs_enabled": lfs_enabled,
                "mentions_disabled": mentions_disabled,
                "prevent_sharing_groups_outside_hierarchy": prevent_sharing_groups_outside_hierarchy,
                "project_creation_level": project_creation_level,
                "request_access_enabled": request_access_enabled,
                "require_two_factor_authentication": require_two_factor_authentication,
                "shared_runners_setting": shared_runners_setting,
                "share_with_group_lock": share_with_group_lock,
                "subgroup_creation_level": subgroup_creation_level,
                "two_factor_grace_period": two_factor_grace_period,
                "visibility": visibility,
                "extra_shared_runners_minutes_limit": extra_shared_runners_minutes_limit,
                "file_template_project_id": file_template_project_id,
                "membership_lock": membership_lock,
                "prevent_forking_outside_group": prevent_forking_outside_group,
                "shared_runners_minutes_limit": shared_runners_minutes_limit,
                "unique_project_download_limit": unique_project_download_limit,
                "unique_project_download_limit_interval_in_seconds": unique_project_download_limit_interval_in_seconds,
                "unique_project_download_limit_allowlist": unique_project_download_limit_allowlist,
                "unique_project_download_limit_alertlist": unique_project_download_limit_alertlist,
                "auto_ban_user_on_excessive_projects_download": auto_ban_user_on_excessive_projects_download,
                "ip_restriction_ranges": ip_restriction_ranges,
                "allowed_email_domains_list": allowed_email_domains_list,
                "wiki_access_level": wiki_access_level,
                "math_rendering_limits_enabled": math_rendering_limits_enabled,
                "lock_math_rendering_limits_enabled": lock_math_rendering_limits_enabled,
                "duo_features_enabled": duo_features_enabled,
                "lock_duo_features_enabled": lock_duo_features_enabled,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "argument": argument,
                "data": data,
            }.items()
            if v is not None
        }
        group = GroupModel(**kwargs)
        if group.group_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint="/groups/{id}/subgroups",
                model=group,
                id_field="group_id",
                id_value=group.group_id,
            )
            parsed_data = [Group(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_group_descendant_groups(
        self,
        *,
        group_id: int | str | None = None,
        name: str | None = None,
        path: str | None = None,
        auto_devops_enabled: bool | None = None,
        avatar: Any = None,
        default_branch: str | None = None,
        default_branch_protection: int | None = None,
        default_branch_protection_defaults: dict[str, Any] | None = None,
        description: str | None = None,
        enabled_git_access_protocol: str | None = None,
        emails_enabled: bool | None = None,
        lfs_enabled: bool | None = None,
        mentions_disabled: bool | None = None,
        prevent_sharing_groups_outside_hierarchy: bool | None = None,
        project_creation_level: str | None = None,
        request_access_enabled: bool | None = None,
        require_two_factor_authentication: bool | None = None,
        shared_runners_setting: str | None = None,
        share_with_group_lock: bool | None = None,
        subgroup_creation_level: str | None = None,
        two_factor_grace_period: int | None = None,
        visibility: str | None = None,
        extra_shared_runners_minutes_limit: int | None = None,
        file_template_project_id: int | str | None = None,
        membership_lock: bool | None = None,
        prevent_forking_outside_group: bool | None = None,
        shared_runners_minutes_limit: int | None = None,
        unique_project_download_limit: int | None = None,
        unique_project_download_limit_interval_in_seconds: int | None = None,
        unique_project_download_limit_allowlist: list[str] | None = None,
        unique_project_download_limit_alertlist: list[int] | None = None,
        auto_ban_user_on_excessive_projects_download: bool | None = None,
        ip_restriction_ranges: str | None = None,
        allowed_email_domains_list: str | None = None,
        wiki_access_level: str | None = None,
        math_rendering_limits_enabled: bool | None = None,
        lock_math_rendering_limits_enabled: bool | None = None,
        duo_features_enabled: bool | None = None,
        lock_duo_features_enabled: bool | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        per_page: int | None = None,
        page: int | None = None,
        argument: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get descendant groups of a specific group.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a list of Group models.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "name": name,
                "path": path,
                "auto_devops_enabled": auto_devops_enabled,
                "avatar": avatar,
                "default_branch": default_branch,
                "default_branch_protection": default_branch_protection,
                "default_branch_protection_defaults": default_branch_protection_defaults,
                "description": description,
                "enabled_git_access_protocol": enabled_git_access_protocol,
                "emails_enabled": emails_enabled,
                "lfs_enabled": lfs_enabled,
                "mentions_disabled": mentions_disabled,
                "prevent_sharing_groups_outside_hierarchy": prevent_sharing_groups_outside_hierarchy,
                "project_creation_level": project_creation_level,
                "request_access_enabled": request_access_enabled,
                "require_two_factor_authentication": require_two_factor_authentication,
                "shared_runners_setting": shared_runners_setting,
                "share_with_group_lock": share_with_group_lock,
                "subgroup_creation_level": subgroup_creation_level,
                "two_factor_grace_period": two_factor_grace_period,
                "visibility": visibility,
                "extra_shared_runners_minutes_limit": extra_shared_runners_minutes_limit,
                "file_template_project_id": file_template_project_id,
                "membership_lock": membership_lock,
                "prevent_forking_outside_group": prevent_forking_outside_group,
                "shared_runners_minutes_limit": shared_runners_minutes_limit,
                "unique_project_download_limit": unique_project_download_limit,
                "unique_project_download_limit_interval_in_seconds": unique_project_download_limit_interval_in_seconds,
                "unique_project_download_limit_allowlist": unique_project_download_limit_allowlist,
                "unique_project_download_limit_alertlist": unique_project_download_limit_alertlist,
                "auto_ban_user_on_excessive_projects_download": auto_ban_user_on_excessive_projects_download,
                "ip_restriction_ranges": ip_restriction_ranges,
                "allowed_email_domains_list": allowed_email_domains_list,
                "wiki_access_level": wiki_access_level,
                "math_rendering_limits_enabled": math_rendering_limits_enabled,
                "lock_math_rendering_limits_enabled": lock_math_rendering_limits_enabled,
                "duo_features_enabled": duo_features_enabled,
                "lock_duo_features_enabled": lock_duo_features_enabled,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "per_page": per_page,
                "page": page,
                "argument": argument,
                "data": data,
            }.items()
            if v is not None
        }
        group = GroupModel(**kwargs)
        if group.group_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint="/groups/{id}/descendant_groups",
                model=group,
                id_field="group_id",
                id_value=group.group_id,
            )
            parsed_data = [Group(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_group_members(
        self,
        *,
        group_id: int | str | None = None,
        project_id: int | str | None = None,
        per_page: int | None = None,
        page: int | None = None,
    ) -> Response:
        """
        Get members of a specific group.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a list of Membership models.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "group_id": group_id,
                "project_id": project_id,
                "per_page": per_page,
                "page": page,
            }.items()
            if v is not None
        }
        members = MembersModel(**kwargs)
        if members.group_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/groups/{segment(members.group_id)}/members",
                model=members,
                id_field="group_id",
                id_value=members.group_id,
            )
            parsed_data = [Membership(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_group_level_rule(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        allow_author_approval: bool | None = None,
        allow_committer_approval: bool | None = None,
        allow_overrides_to_approver_list_per_merge_request: bool | None = None,
        retain_approvals_on_push: bool | None = None,
        selective_code_owner_removals: bool | None = None,
        require_reauthentication_to_approve: bool | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get details of a group-level merge request approval setting.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a MergeRequestRuleSettings model.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "allow_author_approval": allow_author_approval,
                "allow_committer_approval": allow_committer_approval,
                "allow_overrides_to_approver_list_per_merge_request": allow_overrides_to_approver_list_per_merge_request,
                "retain_approvals_on_push": retain_approvals_on_push,
                "selective_code_owner_removals": selective_code_owner_removals,
                "require_reauthentication_to_approve": require_reauthentication_to_approve,
                "data": data,
            }.items()
            if v is not None
        }
        merge_rule_setting = MergeRequestRuleSettingsModel(**kwargs)
        if merge_rule_setting.group_id is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/groups/{segment(merge_rule_setting.group_id)}/merge_request_approval_setting",
                headers=self.headers,
                params=merge_rule_setting.api_parameters,
            )
            response.raise_for_status()
            parsed_data = MergeRequestRuleSettings(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def edit_group_level_rule(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        allow_author_approval: bool | None = None,
        allow_committer_approval: bool | None = None,
        allow_overrides_to_approver_list_per_merge_request: bool | None = None,
        retain_approvals_on_push: bool | None = None,
        selective_code_owner_removals: bool | None = None,
        require_reauthentication_to_approve: bool | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Edit a group-level merge request approval setting.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a MergeRequestRuleSettings model.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "allow_author_approval": allow_author_approval,
                "allow_committer_approval": allow_committer_approval,
                "allow_overrides_to_approver_list_per_merge_request": allow_overrides_to_approver_list_per_merge_request,
                "retain_approvals_on_push": retain_approvals_on_push,
                "selective_code_owner_removals": selective_code_owner_removals,
                "require_reauthentication_to_approve": require_reauthentication_to_approve,
                "data": data,
            }.items()
            if v is not None
        }
        merge_rule_setting = MergeRequestRuleSettingsModel(**kwargs)
        if merge_rule_setting.group_id is None:
            raise MissingParameterError
        try:
            response = self._session.put(
                url=f"{self.url}/groups/{segment(merge_rule_setting.group_id)}/merge_request_approval_setting",
                headers=self.headers,
                json=merge_rule_setting.data,
            )
            response.raise_for_status()
            parsed_data = MergeRequestRuleSettings(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_group_releases(
        self,
        *,
        project_id: int | str | None = None,
        group_id: int | str | None = None,
        order_by: str | None = None,
        sort: str | None = None,
        simple: bool | None = None,
        include_html_description: bool | None = None,
        tag_name: str | None = None,
        description: str | None = None,
        tag_message: str | None = None,
        ref: str | None = None,
        direct_asset_path: str | None = None,
        name: str | None = None,
        milestones: str | None = None,
        released_at: str | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get information about releases in a group.

        Args:
            **kwargs: Additional parameters for the request (e.g., group_id).

        Returns:
            Response: A wrapper containing the original response and a list of Release models.

        Raises:
            MissingParameterError: If the group_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "project_id": project_id,
                "group_id": group_id,
                "order_by": order_by,
                "sort": sort,
                "simple": simple,
                "include_html_description": include_html_description,
                "tag_name": tag_name,
                "description": description,
                "tag_message": tag_message,
                "ref": ref,
                "direct_asset_path": direct_asset_path,
                "name": name,
                "milestones": milestones,
                "released_at": released_at,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
                "data": data,
            }.items()
            if v is not None
        }
        release = ReleaseModel(**kwargs)
        if release.group_id is None:
            raise MissingParameterError
        try:
            response, data = self._fetch_all_pages(
                endpoint=f"/groups/{segment(release.group_id)}/releases",
                model=release,
                id_field="group_id",
                id_value=release.group_id,
            )
            parsed_data = [Release(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_users(
        self,
        *,
        username: str | None = None,
        active: bool | None = None,
        blocked: bool | None = None,
        external: bool | None = None,
        humans: bool | None = None,
        exclude_internal: bool | None = None,
        exclude_external: bool | None = None,
        without_project_bots: bool | None = None,
        extern_uid: str | None = None,
        provider: str | None = None,
        created_before: str | None = None,
        created_after: str | None = None,
        with_custom_attributes: str | None = None,
        sort: str | None = None,
        order_by: str | None = None,
        two_factor: str | None = None,
        without_projects: bool | None = None,
        admins: bool | None = None,
        saml_provider_id: str | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
        sudo: bool | None = None,
        user_id: str | int | None = None,
        email: str | None = None,
        password: str | None = None,
        name: str | None = None,
        admin: bool | None = None,
        skips_confirmation: bool | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get information about users.

        Args:
            **kwargs: Additional parameters for the request (e.g., per_page, page).

        Returns:
            Response: A wrapper containing the original response and a list of User models.

        Raises:
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "username": username,
                "active": active,
                "blocked": blocked,
                "external": external,
                "humans": humans,
                "exclude_internal": exclude_internal,
                "exclude_external": exclude_external,
                "without_project_bots": without_project_bots,
                "extern_uid": extern_uid,
                "provider": provider,
                "created_before": created_before,
                "created_after": created_after,
                "with_custom_attributes": with_custom_attributes,
                "sort": sort,
                "order_by": order_by,
                "two_factor": two_factor,
                "without_projects": without_projects,
                "admins": admins,
                "saml_provider_id": saml_provider_id,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
                "sudo": sudo,
                "user_id": user_id,
                "email": email,
                "password": password,
                "name": name,
                "admin": admin,
                "skips_confirmation": skips_confirmation,
                "data": data,
            }.items()
            if v is not None
        }
        user = UserModel(**kwargs)
        try:
            response, data = self._fetch_all_pages(
                endpoint="/users",
                model=user,
                id_field=None,
                id_value=None,
            )
            parsed_data = [User(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_user(
        self,
        *,
        username: str | None = None,
        active: bool | None = None,
        blocked: bool | None = None,
        external: bool | None = None,
        humans: bool | None = None,
        exclude_internal: bool | None = None,
        exclude_external: bool | None = None,
        without_project_bots: bool | None = None,
        extern_uid: str | None = None,
        provider: str | None = None,
        created_before: str | None = None,
        created_after: str | None = None,
        with_custom_attributes: str | None = None,
        sort: str | None = None,
        order_by: str | None = None,
        two_factor: str | None = None,
        without_projects: bool | None = None,
        admins: bool | None = None,
        saml_provider_id: str | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
        sudo: bool | None = None,
        user_id: str | int | None = None,
        email: str | None = None,
        password: str | None = None,
        name: str | None = None,
        admin: bool | None = None,
        skips_confirmation: bool | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get information about a specific user.

        Args:
            **kwargs: Additional parameters for the request (e.g., user_id).

        Returns:
            Response: A wrapper containing the original response and a User model.

        Raises:
            MissingParameterError: If the user_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "username": username,
                "active": active,
                "blocked": blocked,
                "external": external,
                "humans": humans,
                "exclude_internal": exclude_internal,
                "exclude_external": exclude_external,
                "without_project_bots": without_project_bots,
                "extern_uid": extern_uid,
                "provider": provider,
                "created_before": created_before,
                "created_after": created_after,
                "with_custom_attributes": with_custom_attributes,
                "sort": sort,
                "order_by": order_by,
                "two_factor": two_factor,
                "without_projects": without_projects,
                "admins": admins,
                "saml_provider_id": saml_provider_id,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
                "sudo": sudo,
                "user_id": user_id,
                "email": email,
                "password": password,
                "name": name,
                "admin": admin,
                "skips_confirmation": skips_confirmation,
                "data": data,
            }.items()
            if v is not None
        }
        user = UserModel(**kwargs)
        if user.user_id is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/users/{segment(user.user_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = User(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_namespaces(
        self,
        *,
        namespace_id: int | str | None = None,
        search: str | None = None,
        owned_only: bool | None = None,
        top_level_only: bool | None = None,
        max_pages: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get information about namespaces.

        Args:
            **kwargs: Additional parameters for the request (e.g., per_page).

        Returns:
            Response: A wrapper containing the original response and a list of Namespace models.

        Raises:
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "namespace_id": namespace_id,
                "search": search,
                "owned_only": owned_only,
                "top_level_only": top_level_only,
                "max_pages": max_pages,
                "data": data,
            }.items()
            if v is not None
        }
        namespace = NamespaceModel(**kwargs)
        try:
            response, data = self._fetch_all_pages(
                endpoint="/namespaces",
                model=namespace,
                id_field=None,
                id_value=None,
            )
            parsed_data = [Namespace(**item) for item in data]
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def get_namespace(
        self,
        *,
        namespace_id: int | str | None = None,
        search: str | None = None,
        owned_only: bool | None = None,
        top_level_only: bool | None = None,
        max_pages: int | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Get information about a specific namespace.

        Args:
            **kwargs: Additional parameters for the request (e.g., namespace_id).

        Returns:
            Response: A wrapper containing the original response and a Namespace model.

        Raises:
            MissingParameterError: If the namespace_id is missing.
            ParameterError: If invalid parameters are provided.
        """
        kwargs = {
            k: v
            for k, v in {
                "namespace_id": namespace_id,
                "search": search,
                "owned_only": owned_only,
                "top_level_only": top_level_only,
                "max_pages": max_pages,
                "data": data,
            }.items()
            if v is not None
        }
        namespace = NamespaceModel(**kwargs)
        if namespace.namespace_id is None:
            raise MissingParameterError
        try:
            response = self._session.get(
                url=f"{self.url}/namespaces/{segment(namespace.namespace_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = Namespace(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def create_user(
        self,
        *,
        username: str | None = None,
        active: bool | None = None,
        blocked: bool | None = None,
        external: bool | None = None,
        humans: bool | None = None,
        exclude_internal: bool | None = None,
        exclude_external: bool | None = None,
        without_project_bots: bool | None = None,
        extern_uid: str | None = None,
        provider: str | None = None,
        created_before: str | None = None,
        created_after: str | None = None,
        with_custom_attributes: str | None = None,
        sort: str | None = None,
        order_by: str | None = None,
        two_factor: str | None = None,
        without_projects: bool | None = None,
        admins: bool | None = None,
        saml_provider_id: str | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
        sudo: bool | None = None,
        user_id: str | int | None = None,
        email: str | None = None,
        password: str | None = None,
        name: str | None = None,
        admin: bool | None = None,
        skips_confirmation: bool | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Create a new user.
        """
        kwargs = {
            k: v
            for k, v in {
                "username": username,
                "active": active,
                "blocked": blocked,
                "external": external,
                "humans": humans,
                "exclude_internal": exclude_internal,
                "exclude_external": exclude_external,
                "without_project_bots": without_project_bots,
                "extern_uid": extern_uid,
                "provider": provider,
                "created_before": created_before,
                "created_after": created_after,
                "with_custom_attributes": with_custom_attributes,
                "sort": sort,
                "order_by": order_by,
                "two_factor": two_factor,
                "without_projects": without_projects,
                "admins": admins,
                "saml_provider_id": saml_provider_id,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
                "sudo": sudo,
                "user_id": user_id,
                "email": email,
                "password": password,
                "name": name,
                "admin": admin,
                "skips_confirmation": skips_confirmation,
                "data": data,
            }.items()
            if v is not None
        }
        user = UserModel(**kwargs)
        if (
            user.email is None
            or user.password is None
            or user.username is None
            or user.name is None
        ):
            raise MissingParameterError(
                "Missing required parameters for user creation (email, password, username, name)"
            )
        try:
            response = self._session.post(
                url=f"{self.url}/users",
                json=user.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = User(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def update_user(
        self,
        *,
        username: str | None = None,
        active: bool | None = None,
        blocked: bool | None = None,
        external: bool | None = None,
        humans: bool | None = None,
        exclude_internal: bool | None = None,
        exclude_external: bool | None = None,
        without_project_bots: bool | None = None,
        extern_uid: str | None = None,
        provider: str | None = None,
        created_before: str | None = None,
        created_after: str | None = None,
        with_custom_attributes: str | None = None,
        sort: str | None = None,
        order_by: str | None = None,
        two_factor: str | None = None,
        without_projects: bool | None = None,
        admins: bool | None = None,
        saml_provider_id: str | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
        sudo: bool | None = None,
        user_id: str | int | None = None,
        email: str | None = None,
        password: str | None = None,
        name: str | None = None,
        admin: bool | None = None,
        skips_confirmation: bool | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Update an existing user.
        """
        kwargs = {
            k: v
            for k, v in {
                "username": username,
                "active": active,
                "blocked": blocked,
                "external": external,
                "humans": humans,
                "exclude_internal": exclude_internal,
                "exclude_external": exclude_external,
                "without_project_bots": without_project_bots,
                "extern_uid": extern_uid,
                "provider": provider,
                "created_before": created_before,
                "created_after": created_after,
                "with_custom_attributes": with_custom_attributes,
                "sort": sort,
                "order_by": order_by,
                "two_factor": two_factor,
                "without_projects": without_projects,
                "admins": admins,
                "saml_provider_id": saml_provider_id,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
                "sudo": sudo,
                "user_id": user_id,
                "email": email,
                "password": password,
                "name": name,
                "admin": admin,
                "skips_confirmation": skips_confirmation,
                "data": data,
            }.items()
            if v is not None
        }
        user = UserModel(**kwargs)
        if user.user_id is None:
            raise MissingParameterError("Missing user_id")
        try:
            response = self._session.put(
                url=f"{self.url}/users/{segment(user.user_id)}",
                json=user.data,
                headers=self.headers,
            )
            response.raise_for_status()
            parsed_data = User(**response.json())
            return Response(response=response, data=parsed_data)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def delete_user(
        self,
        *,
        username: str | None = None,
        active: bool | None = None,
        blocked: bool | None = None,
        external: bool | None = None,
        humans: bool | None = None,
        exclude_internal: bool | None = None,
        exclude_external: bool | None = None,
        without_project_bots: bool | None = None,
        extern_uid: str | None = None,
        provider: str | None = None,
        created_before: str | None = None,
        created_after: str | None = None,
        with_custom_attributes: str | None = None,
        sort: str | None = None,
        order_by: str | None = None,
        two_factor: str | None = None,
        without_projects: bool | None = None,
        admins: bool | None = None,
        saml_provider_id: str | None = None,
        total_pages: int | None = None,
        max_pages: int | None = None,
        page: int | None = None,
        per_page: int | None = None,
        sudo: bool | None = None,
        user_id: str | int | None = None,
        email: str | None = None,
        password: str | None = None,
        name: str | None = None,
        admin: bool | None = None,
        skips_confirmation: bool | None = None,
        data: dict[str, Any] | None = None,
    ) -> Response:
        """
        Delete a user.
        """
        kwargs = {
            k: v
            for k, v in {
                "username": username,
                "active": active,
                "blocked": blocked,
                "external": external,
                "humans": humans,
                "exclude_internal": exclude_internal,
                "exclude_external": exclude_external,
                "without_project_bots": without_project_bots,
                "extern_uid": extern_uid,
                "provider": provider,
                "created_before": created_before,
                "created_after": created_after,
                "with_custom_attributes": with_custom_attributes,
                "sort": sort,
                "order_by": order_by,
                "two_factor": two_factor,
                "without_projects": without_projects,
                "admins": admins,
                "saml_provider_id": saml_provider_id,
                "total_pages": total_pages,
                "max_pages": max_pages,
                "page": page,
                "per_page": per_page,
                "sudo": sudo,
                "user_id": user_id,
                "email": email,
                "password": password,
                "name": name,
                "admin": admin,
                "skips_confirmation": skips_confirmation,
                "data": data,
            }.items()
            if v is not None
        }
        user = UserModel(**kwargs)
        if user.user_id is None:
            raise MissingParameterError("Missing user_id")
        try:
            response = self._session.delete(
                url=f"{self.url}/users/{segment(user.user_id)}",
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(response=response, data=None)
        except ValidationError as e:
            raise ParameterError(f"Invalid parameters: {e.errors()}") from e

    def find_user(
        self,
        *,
        email: str | None = None,
        username: str | None = None,
        provider: str | None = None,
        extern_uid: str | None = None,
    ) -> Response:
        """
        Find one user by e-mail, username or identity link, exactly.

        The read-only tool behind ``gitlab_find_user``. The username is asked
        for with GitLab's exact ``username=`` parameter, the e-mail pages
        through every ``search`` result and the identity link keeps the
        documented ``provider``+``extern_uid`` lookup. Every lookup pages with
        ``per_page=100`` and follows the upstream pagination headers to the
        end, so no page-size shortcut hides a user who exists, and the answer
        keeps only exact matches, never a search fragment. One exact match
        returns one condensed user with its identities; no match answers a
        typed empty result (``found: false``), not an error. Two accounts with
        the same value refuse ``USER_LOOKUP_AMBIGUOUS``; a lookup that
        outgrows the hard cap refuses ``USER_LOOKUP_TOO_BROAD`` instead of
        truncating; no key or two keys refuse ``INVALID_INPUT``. The result
        carries no token, no password and no e-mail of another user.

        Raises:
            RefusalError: With code INVALID_INPUT, USER_LOOKUP_AMBIGUOUS or
                USER_LOOKUP_TOO_BROAD.
        """
        identity_complete = provider is not None and extern_uid is not None
        identity_partial = (provider is None) != (extern_uid is None)
        keys_given = sum([email is not None, username is not None, identity_complete])
        if identity_partial or keys_given != 1:
            raise RefusalError(
                "INVALID_INPUT",
                "INVALID_INPUT: give exactly one of email, username or "
                "provider with extern_uid",
            )
        if identity_complete:
            params = {"provider": provider, "extern_uid": extern_uid}
        elif username is not None:
            params = {"username": username}
        else:
            assert email is not None
            params = {"search": email}
        users, response = self._lookup_users(params)
        if identity_complete:
            assert provider is not None and extern_uid is not None
            carrying = [user for user in users if user.get("identities")]
            if carrying:
                matches = [
                    user
                    for user in users
                    if any(
                        identity.get("provider") == provider
                        and identity.get("extern_uid") == extern_uid
                        for identity in user.get("identities") or []
                    )
                ]
            else:
                # The server already filtered by provider and extern_uid.
                matches = users
        elif email is not None:
            matches = [
                user
                for user in users
                if str(user.get("email") or "").casefold() == email.casefold()
            ]
        else:
            assert username is not None
            matches = [
                user
                for user in users
                if str(user.get("username") or "").casefold() == username.casefold()
            ]
        if not matches:
            return Response(response=response, data=UserLookup(found=False))
        if len(matches) > 1:
            raise RefusalError(
                UserLookupRefusal.AMBIGUOUS,
                f"{UserLookupRefusal.AMBIGUOUS}: "
                f"{len(matches)} accounts hold the value",
            )
        user = matches[0]
        lookup = UserLookup(
            found=True,
            id=user.get("id"),
            username=user.get("username"),
            state=user.get("state"),
            is_admin=user.get("is_admin"),
            is_external=user.get("external"),
            identities=[
                Identity(
                    provider=identity.get("provider"),
                    extern_uid=identity.get("extern_uid"),
                )
                for identity in user.get("identities") or []
            ],
        )
        return Response(response=response, data=lookup)

    def _lookup_users(
        self, params: dict[str, Any]
    ) -> tuple[list[Any], requests.Response]:
        """Every page of one user lookup, or the typed too-broad refusal.

        The lookup pages with ``per_page=`` ``USER_LOOKUP_PAGE_SIZE`` and
        follows the upstream pagination headers (``x-next-page``, then the
        ``Link`` header's ``rel="next"``) to the end, so no page-size
        shortcut hides a user who exists. A lookup that still holds a next
        page after ``USER_LOOKUP_MAX_PAGES`` pages refuses
        ``USER_LOOKUP_TOO_BROAD`` instead of answering a truncated set
        (CONN-GITLAB-API-R009.1.3).
        """
        page_params = {**params, "per_page": USER_LOOKUP_PAGE_SIZE}
        users: list[Any] = []
        for _ in range(USER_LOOKUP_MAX_PAGES):
            response = self._session.get(
                url=f"{self.url}/users",
                params=page_params,
                headers=self.headers,
            )
            response.raise_for_status()
            payload = response.json()
            users.extend(payload if isinstance(payload, list) else [])
            next_page = _next_page(response)
            if next_page is None:
                return users, response
            page_params["page"] = next_page
        raise RefusalError(
            UserLookupRefusal.TOO_BROAD,
            f"{UserLookupRefusal.TOO_BROAD}: the lookup holds more than "
            f"{USER_LOOKUP_MAX_PAGES} pages of {USER_LOOKUP_PAGE_SIZE} users",
        )

    @staticmethod
    def _refuse_lifecycle_extras(extra: dict[str, Any]) -> None:
        """Refuse secret or administrator arguments before any request.

        The federated tools never accept a password and never make an
        administrator. A password-like argument refuses ``PASSWORD_NOT_ALLOWED``
        and an administrator-like argument refuses ``ADMIN_NOT_ALLOWED``; any
        other undeclared argument refuses ``INVALID_INPUT``.
        """
        for key in extra:
            lowered = str(key).casefold()
            if "password" in lowered or lowered.endswith("_secret"):
                raise RefusalError(
                    "PASSWORD_NOT_ALLOWED",
                    "PASSWORD_NOT_ALLOWED: the tool never accepts a password",
                )
            if lowered in ("admin", "is_admin", "can_admin"):
                raise RefusalError(
                    "ADMIN_NOT_ALLOWED",
                    "ADMIN_NOT_ALLOWED: the tool never makes an administrator",
                )
        if extra:
            raise RefusalError(
                "INVALID_INPUT",
                f"INVALID_INPUT: undeclared arguments: {sorted(extra)}",
            )

    # Row: CONN-GITLAB-API-R009.2
    # The destructive effect is the owner-approval gate until the SDK's
    # approval_required lands: arbora's plan and the owner approve through it.
    @destructive_operation
    def ensure_federated_user(
        self,
        *,
        username: str | None = None,
        email: str | None = None,
        name: str | None = None,
        provider: str | None = None,
        extern_uid: str | None = None,
        external: bool = False,
        can_create_group: bool = False,
        projects_limit: int | None = None,
        link_existing: bool = False,
        **extra: Any,
    ) -> Response:
        """
        Ensure a federated user exists with its identity link and no local password.

        A person-lifecycle write: the served tool carries the destructive
        effect, the owner-approval gate until ``approval_required`` lands. The
        injected ``confirm`` argument is the second layer; the approval comes
        from arbora's plan and the owner, never from this flag.

        The write tool behind ``gitlab_ensure_federated_user``. The user is
        found by the identity link, then by e-mail. No match creates the user
        with ``skip_confirmation`` and ``force_random_password`` and the
        identity link, so the account has no usable local password and a first
        sign-in through the identity provider attaches to it. An existing user
        with the e-mail and no link gets the link only when the caller sets
        ``link_existing``, and is otherwise refused ``USER_EXISTS_UNLINKED``.
        The tool never accepts a password (no password field exists in the tool
        schema) and never makes an administrator. The result holds the user id
        and one of ``created``, ``linked`` or ``unchanged``.

        Raises:
            RefusalError: With code PASSWORD_NOT_ALLOWED, ADMIN_NOT_ALLOWED,
                USER_EXISTS_UNLINKED, USER_LOOKUP_AMBIGUOUS or INVALID_INPUT.
        """
        self._refuse_lifecycle_extras(extra)
        missing = [
            field
            for field, value in (
                ("username", username),
                ("email", email),
                ("name", name),
                ("provider", provider),
                ("extern_uid", extern_uid),
            )
            if value is None or value == ""
        ]
        if missing:
            raise RefusalError(
                "INVALID_INPUT",
                f"INVALID_INPUT: missing required fields: {missing}",
            )
        assert provider is not None and extern_uid is not None
        by_link = self.find_user(provider=provider, extern_uid=extern_uid)
        linked = by_link.data
        if getattr(linked, "found", False):
            return Response(
                response=by_link.response,
                data=FederatedEnsureResult(user_id=linked.id, result="unchanged"),
            )
        by_email = self.find_user(email=email)
        found = by_email.data
        if getattr(found, "found", False):
            has_link = any(
                identity.provider == provider and identity.extern_uid == extern_uid
                for identity in found.identities or []
            )
            if has_link:
                return Response(
                    response=by_email.response,
                    data=FederatedEnsureResult(user_id=found.id, result="unchanged"),
                )
            if not link_existing:
                raise RefusalError(
                    "USER_EXISTS_UNLINKED",
                    "USER_EXISTS_UNLINKED: the e-mail holds an account with no "
                    "identity link; set link_existing to attach it",
                )
            response = self._session.post(
                url=f"{self.url}/users/{segment(found.id)}",
                json={"provider": provider, "extern_uid": extern_uid},
                headers=self.headers,
            )
            response.raise_for_status()
            return Response(
                response=response,
                data=FederatedEnsureResult(user_id=found.id, result="linked"),
            )
        payload: dict[str, Any] = {
            "username": username,
            "email": email,
            "name": name,
            "provider": provider,
            "extern_uid": extern_uid,
            "skip_confirmation": True,
            "force_random_password": True,
            "external": external,
            "can_create_group": can_create_group,
        }
        if projects_limit is not None:
            payload["projects_limit"] = projects_limit
        response = self._session.post(
            url=f"{self.url}/users",
            json=payload,
            headers=self.headers,
        )
        if response.status_code in (400, 422):
            # The username or e-mail lost a race to another create: re-read
            # and report the state the account now holds.
            raced = self.find_user(email=email)
            raced_found = raced.data
            if getattr(raced_found, "found", False):
                has_link = any(
                    identity.provider == provider and identity.extern_uid == extern_uid
                    for identity in raced_found.identities or []
                )
                if has_link:
                    return Response(
                        response=raced.response,
                        data=FederatedEnsureResult(
                            user_id=raced_found.id, result="unchanged"
                        ),
                    )
                if not link_existing:
                    raise RefusalError(
                        "USER_EXISTS_UNLINKED",
                        "USER_EXISTS_UNLINKED: the e-mail holds an account with "
                        "no identity link; set link_existing to attach it",
                    )
                response = self._session.post(
                    url=f"{self.url}/users/{segment(raced_found.id)}",
                    json={"provider": provider, "extern_uid": extern_uid},
                    headers=self.headers,
                )
                response.raise_for_status()
                return Response(
                    response=response,
                    data=FederatedEnsureResult(user_id=raced_found.id, result="linked"),
                )
        response.raise_for_status()
        created = response.json()
        return Response(
            response=response,
            data=FederatedEnsureResult(user_id=created.get("id"), result="created"),
        )

    # Row: CONN-GITLAB-API-R009.3
    # The destructive effect is the owner-approval gate until the SDK's
    # approval_required lands: arbora's plan and the owner approve through it.
    @destructive_operation
    def set_user_state(
        self,
        *,
        user_id: int | str | None = None,
        state: str | None = None,
        **extra: Any,
    ) -> Response:
        """
        Set a user's state: active, blocked or deactivated.

        A person-lifecycle write: the served tool carries the destructive
        effect, the owner-approval gate until ``approval_required`` lands. The
        injected ``confirm`` argument is the second layer; the approval comes
        from arbora's plan and the owner, never from this flag.

        The write tool behind ``gitlab_set_user_state``. The current state is
        read first (GET /users/:id); a user already in the state reports
        ``unchanged`` and nothing is sent. Otherwise the block, unblock,
        deactivate or activate operation that reaches the state is called
        (POST /users/:id/block, unblock, deactivate or activate). Offboarding
        uses ``blocked``, which keeps the user's projects, comments and history.
        The tool never deletes an account; ``gitlab_delete_user`` stays a
        separate destructive tool with its approval. An administrator is never
        blocked or deactivated, and the caller's own account is never changed:
        both refuse ``ADMIN_STATE_REFUSED``.

        Raises:
            RefusalError: With code ADMIN_STATE_REFUSED, USER_NOT_FOUND or
                INVALID_INPUT.
        """
        self._refuse_lifecycle_extras(extra)
        if state not in ("active", "blocked", "deactivated"):
            raise RefusalError(
                "INVALID_INPUT",
                "INVALID_INPUT: state must be active, blocked or deactivated",
            )
        if user_id is None or user_id == "":
            raise RefusalError("INVALID_INPUT", "INVALID_INPUT: user_id is required")
        response = self._session.get(
            url=f"{self.url}/users/{segment(user_id)}",
            headers=self.headers,
        )
        if response.status_code == 404:
            raise RefusalError(
                "USER_NOT_FOUND", f"USER_NOT_FOUND: no user with id {user_id}"
            )
        response.raise_for_status()
        user = response.json()
        current = str(user.get("state") or "")
        if current == state:
            return Response(
                response=response,
                data=UserStateResult(
                    user_id=user.get("id"),
                    previous_state=current,
                    state=state,
                    result="unchanged",
                ),
            )
        if user.get("is_admin") and state != "active":
            raise RefusalError(
                "ADMIN_STATE_REFUSED",
                "ADMIN_STATE_REFUSED: an administrator is never blocked or deactivated",
            )
        caller = self._session.get(url=f"{self.url}/user", headers=self.headers)
        caller.raise_for_status()
        caller_user = caller.json()
        if str(caller_user.get("id")) == str(user_id) and state != "active":
            raise RefusalError(
                "ADMIN_STATE_REFUSED",
                "ADMIN_STATE_REFUSED: the caller never changes their own state "
                "through this tool",
            )
        operation = {
            ("active", "blocked"): "block",
            ("active", "deactivated"): "deactivate",
            ("blocked", "active"): "unblock",
            ("deactivated", "active"): "activate",
            ("blocked", "deactivated"): "deactivate",
            ("deactivated", "blocked"): "block",
        }[(current, state)]
        write = self._session.post(
            url=f"{self.url}/users/{segment(user_id)}/{operation}",
            headers=self.headers,
        )
        if write.status_code == 404:
            raise RefusalError(
                "USER_NOT_FOUND", f"USER_NOT_FOUND: no user with id {user_id}"
            )
        write.raise_for_status()
        return Response(
            response=write,
            data=UserStateResult(
                user_id=user.get("id"),
                previous_state=current,
                state=state,
                result="changed",
            ),
        )

    # Row: CONN-GITLAB-API-R009.4
    # The destructive effect is the owner-approval gate until the SDK's
    # approval_required lands: arbora's plan and the owner approve through it.
    @destructive_operation
    def set_member(
        self,
        *,
        scope: str | None = None,
        scope_id: int | str | None = None,
        user_id: int | str | None = None,
        access_level: str | int | None = None,
        expires_at: str | None = None,
        **extra: Any,
    ) -> Response:
        """
        Add, change or remove a group or project member at a bounded access level.

        A person-lifecycle write: the served tool carries the destructive
        effect, the owner-approval gate until ``approval_required`` lands. The
        injected ``confirm`` argument is the second layer; the approval comes
        from arbora's plan and the owner, never from this flag.

        The write tool behind ``gitlab_set_member``. The scope is ``group`` or
        ``project``, its id and a user id; ``access_level`` is ``guest`` (10),
        ``reporter`` (20) or ``developer`` (30), or ``none`` to remove. The
        caller chooses the level; the tool has no default above ``reporter``.
        A member at the level reports ``unchanged``; a member at another level
        is changed; ``none`` on a non-member reports ``unchanged``. A level of
        maintainer or owner refuses ``ACCESS_LEVEL_NOT_ALLOWED``, so a person
        never gets management rights through this tool.

        Raises:
            RefusalError: With code ACCESS_LEVEL_NOT_ALLOWED,
                MEMBER_SCOPE_NOT_FOUND, USER_NOT_FOUND or INVALID_INPUT.
        """
        self._refuse_lifecycle_extras(extra)
        if scope not in ("group", "project"):
            raise RefusalError(
                "INVALID_INPUT", "INVALID_INPUT: scope must be group or project"
            )
        if scope_id is None or scope_id == "":
            raise RefusalError("INVALID_INPUT", "INVALID_INPUT: scope_id is required")
        if user_id is None or user_id == "":
            raise RefusalError("INVALID_INPUT", "INVALID_INPUT: user_id is required")
        level = _bounded_member_level(access_level)
        base = f"{self.url}/{'groups' if scope == 'group' else 'projects'}/{segment(scope_id)}/members"
        user_check = self._session.get(
            url=f"{self.url}/users/{segment(user_id)}",
            headers=self.headers,
        )
        if user_check.status_code == 404:
            raise RefusalError(
                "USER_NOT_FOUND", f"USER_NOT_FOUND: no user with id {user_id}"
            )
        user_check.raise_for_status()
        current = self._session.get(
            url=f"{base}/{segment(user_id)}",
            headers=self.headers,
        )
        member = None
        if current.status_code == 200:
            member = current.json()
        elif current.status_code != 404:
            current.raise_for_status()
        if level is None:
            if member is None:
                return Response(
                    response=current,
                    data=MemberSetResult(
                        scope=scope,
                        scope_id=scope_id,
                        user_id=user_id,
                        access_level=None,
                        result="unchanged",
                    ),
                )
            remove = self._session.delete(
                url=f"{base}/{segment(user_id)}",
                headers=self.headers,
            )
            if remove.status_code == 404:
                # Another caller removed the member first: the state holds.
                return Response(
                    response=remove,
                    data=MemberSetResult(
                        scope=scope,
                        scope_id=scope_id,
                        user_id=user_id,
                        access_level=None,
                        result="unchanged",
                    ),
                )
            remove.raise_for_status()
            return Response(
                response=remove,
                data=MemberSetResult(
                    scope=scope,
                    scope_id=scope_id,
                    user_id=user_id,
                    access_level=None,
                    result="changed",
                ),
            )
        if member is not None and int(member.get("access_level") or 0) == level:
            return Response(
                response=current,
                data=MemberSetResult(
                    scope=scope,
                    scope_id=scope_id,
                    user_id=user_id,
                    access_level=level,
                    result="unchanged",
                ),
            )
        body: dict[str, Any] = {"access_level": level}
        if expires_at is not None:
            body["expires_at"] = expires_at
        if member is None:
            write = self._session.post(
                url=base,
                json={"user_id": user_id, **body},
                headers=self.headers,
            )
        else:
            write = self._session.put(
                url=f"{base}/{segment(user_id)}",
                json=body,
                headers=self.headers,
            )
        if write.status_code == 404:
            raise RefusalError(
                "MEMBER_SCOPE_NOT_FOUND",
                f"MEMBER_SCOPE_NOT_FOUND: no {scope} with id {scope_id}",
            )
        write.raise_for_status()
        return Response(
            response=write,
            data=MemberSetResult(
                scope=scope,
                scope_id=scope_id,
                user_id=user_id,
                access_level=level,
                result="changed",
            ),
        )


def _next_page(response: requests.Response) -> int | None:
    """The page the upstream points to next, or ``None`` at the end.

    GitLab answers ``x-next-page`` while a next page exists and carries the
    same pointer in the ``Link`` header's ``rel="next"``; either one pages
    the lookup on, and a reply with neither ends it
    (CONN-GITLAB-API-R009.1.2).
    """
    header = (response.headers.get("x-next-page") or "").strip()
    if header.isdigit():
        return int(header)
    link = response.headers.get("Link") or ""
    for part in link.split(","):
        if 'rel="next"' in part:
            match = re.search(r"[?&]page=(\d+)", part)
            if match:
                return int(match.group(1))
    return None


def _bounded_member_level(access_level: str | int | None) -> int | None:
    """Map a requested level to its number, refusing management levels.

    ``guest`` (10), ``reporter`` (20) and ``developer`` (30) pass; ``none``
    answers ``None`` to remove a membership. ``maintainer`` (40) and ``owner``
    (50) refuse ``ACCESS_LEVEL_NOT_ALLOWED``; anything else refuses
    ``INVALID_INPUT``.
    """
    if access_level is None:
        raise RefusalError("INVALID_INPUT", "INVALID_INPUT: access_level is required")
    if isinstance(access_level, bool):
        raise RefusalError(
            "INVALID_INPUT", "INVALID_INPUT: access_level must be a level name"
        )
    if isinstance(access_level, str):
        key = access_level.strip().casefold()
        if key in ("maintainer", "owner"):
            raise RefusalError(
                "ACCESS_LEVEL_NOT_ALLOWED",
                "ACCESS_LEVEL_NOT_ALLOWED: maintainer and owner are refused; "
                "a person never gets management rights through this tool",
            )
        if key in ("guest", "reporter", "developer"):
            return {"guest": 10, "reporter": 20, "developer": 30}[key]
        if key == "none":
            return None
        raise RefusalError(
            "INVALID_INPUT", f"INVALID_INPUT: unknown access_level {access_level!r}"
        )
    if access_level in (40, 50):
        raise RefusalError(
            "ACCESS_LEVEL_NOT_ALLOWED",
            "ACCESS_LEVEL_NOT_ALLOWED: maintainer and owner are refused; "
            "a person never gets management rights through this tool",
        )
    if access_level in (10, 20, 30):
        return int(access_level)
    raise RefusalError(
        "INVALID_INPUT", f"INVALID_INPUT: unknown access_level {access_level!r}"
    )
