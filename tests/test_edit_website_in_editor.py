"""EditWebsiteInEditorUseCase, against a fake KantanApi (no HTTP)."""
from __future__ import annotations

from kantan_cms_mcp.applications.use_cases.edit_website_in_editor import (
    EditWebsiteInEditorUseCase,
)


class FakeApi:
    def __init__(self, result=None):
        self.calls = []
        self._result = result or {"ok": True, "text": "", "changed": []}

    def edit_website_in_editor(
        self,
        project_id,
        prompt,
        current_path=None,
        selection=None,
    ):
        self.calls.append((project_id, prompt, current_path, selection))
        return self._result


def test_passes_instruction_page_and_block():
    api = FakeApi(result={"ok": True, "changed": ["/pricing"]})
    out = EditWebsiteInEditorUseCase(api).execute(
        "p-1", "  Add an FAQ  ", "/pricing", "HeroBlock-abc"
    )
    assert out["ok"] is True
    # instruction trimmed; block_id becomes a {id} selection
    assert api.calls == [("p-1", "Add an FAQ", "/pricing", {"id": "HeroBlock-abc"})]


def test_page_and_block_optional():
    api = FakeApi()
    EditWebsiteInEditorUseCase(api).execute("p-1", "Make it darker")
    assert api.calls == [("p-1", "Make it darker", None, None)]


def test_empty_instruction_rejected_without_calling_api():
    api = FakeApi()
    out = EditWebsiteInEditorUseCase(api).execute("p-1", "   ")
    assert out["ok"] is False
    assert api.calls == []
