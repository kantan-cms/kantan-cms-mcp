"""Create a project — thin wrapper over the backend's create endpoint.

Builds the correct nested {"project": {...}} payload so callers pass plain
arguments instead of hand-shaping the body. Hand-built flat bodies sent through
the generic request tool dropped the required `project` wrapper and 422'd.
"""
from __future__ import annotations

from kantan_cms_mcp.domains.kantan_api import KantanApi


class CreateProjectUseCase:
    def __init__(self, api: KantanApi):
        self._api = api

    def execute(
        self,
        name: str,
        description: str | None = None,
        tenant_id: str | None = None,
    ) -> dict:
        return self._api.create_project(name, description, tenant_id)
