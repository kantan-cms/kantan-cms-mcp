"""Edit an existing website in the Web Editor from a plain-language instruction.

The Web Editor can apply an AI edit to a project's already-generated site — the
same agent that powers its in-app chat, run headlessly. The backend proxies this
to the editor, forwarding the user's MCP key, so the edit runs as the user
against their project's saved site and is billed to their account.

This blocks until the editor finishes (minutes). The project's tenant needs an
active subscription / AI credits, like any AI run.
"""
from __future__ import annotations

from kantan_cms_mcp.domains.kantan_api import KantanApi


class EditWebsiteInEditorUseCase:
    def __init__(self, api: KantanApi):
        self._api = api

    def execute(
        self,
        project_id: str,
        instruction: str,
        page_path: str | None = None,
        block_id: str | None = None,
    ) -> dict:
        prompt = (instruction or "").strip()
        if not prompt:
            return {"ok": False, "detail": "instruction is required"}
        selection = {"id": block_id} if block_id else None
        return self._api.edit_website_in_editor(
            project_id,
            prompt,
            page_path,
            selection,
        )
