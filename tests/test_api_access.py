"""ApiAccessUseCase: discovery parsing + convenience routing, against a fake
KantanApi (no HTTP)."""
from __future__ import annotations

from kantan_cms_mcp.applications.use_cases.api_access import ApiAccessUseCase


class FakeApi:
    def __init__(self, openapi=None):
        self.calls = []
        self._openapi = openapi or {}

    def request(self, method, path, body=None, project_id=None):
        self.calls.append((method, path, body, project_id))
        return {"ok": True}

    def get_openapi(self):
        return self._openapi


def test_endpoints_flattens_openapi():
    api = FakeApi(
        {
            "paths": {
                "/collections": {
                    "post": {"summary": "Create collection"},
                    "get": {"summary": "List collections"},
                },
                "/installations/": {"post": {"operationId": "install_app"}},
                "/ignored": {"parameters": []},  # non-method key skipped
            }
        }
    )
    eps = ApiAccessUseCase(api).endpoints()

    assert {"method": "POST", "path": "/collections", "summary": "Create collection"} in eps
    assert {"method": "GET", "path": "/collections", "summary": "List collections"} in eps
    # operationId used when summary absent
    assert {"method": "POST", "path": "/installations/", "summary": "install_app"} in eps
    # non-HTTP keys ("parameters") are not treated as operations
    assert all(e["path"] != "/ignored" for e in eps)
    # sorted by (path, method)
    assert eps == sorted(eps, key=lambda e: (e["path"], e["method"]))


def test_create_collection_routing():
    api = FakeApi()
    ApiAccessUseCase(api).create_collection("p-1", "Blog", "blog", description="d")
    method, path, body, project_id = api.calls[-1]
    assert (method, path, project_id) == ("POST", "/collections", "p-1")
    assert body == {"name": "Blog", "type": "blog", "description": "d", "icon": None}


def test_install_and_configure_routing():
    api = FakeApi()
    uc = ApiAccessUseCase(api)
    uc.install_app("p-1", "buffer")
    assert api.calls[-1] == ("POST", "/installations/", {"app_id": "buffer"}, "p-1")
    uc.configure_app("p-1", "i1", {"token": "x"})
    assert api.calls[-1] == (
        "PATCH",
        "/installations/i1",
        {"config": {"token": "x"}},
        "p-1",
    )


def test_create_record_routing():
    api = FakeApi()
    ApiAccessUseCase(api).create_record("p-1", "c1", {"title": "Hello"})
    assert api.calls[-1] == (
        "POST",
        "/collections/c1/records/",
        {"data": {"title": "Hello"}},
        "p-1",
    )


def test_record_crud_routing():
    api = FakeApi()
    uc = ApiAccessUseCase(api)

    uc.list_records("p-1", "c1", page_size=10, page_num=2)
    assert api.calls[-1] == (
        "GET", "/collections/c1/records/?page_size=10&page_num=2", None, "p-1",
    )

    uc.get_record("p-1", "c1", "r9")
    assert api.calls[-1] == ("GET", "/collections/c1/records/r9", None, "p-1")

    uc.update_record("p-1", "c1", "r9", {"title": "New"})
    assert api.calls[-1] == (
        "PATCH", "/collections/c1/records/r9", {"data": {"title": "New"}}, "p-1",
    )

    uc.delete_record("p-1", "c1", "r9")
    assert api.calls[-1] == ("DELETE", "/collections/c1/records/r9", None, "p-1")


def test_collection_update_delete_routing():
    api = FakeApi()
    uc = ApiAccessUseCase(api)
    uc.update_collection("p-1", "c1", name="New", icon=None)
    assert api.calls[-1] == ("PATCH", "/collections/c1", {"name": "New"}, "p-1")
    uc.delete_collection("p-1", "c1")
    assert api.calls[-1] == ("DELETE", "/collections/c1", None, "p-1")


def test_bulk_records_routing():
    api = FakeApi()
    uc = ApiAccessUseCase(api)
    uc.bulk_create_records("p-1", "c1", [{"t": 1}])
    assert api.calls[-1] == (
        "POST", "/collections/c1/records/bulk", {"records": [{"t": 1}]}, "p-1",
    )
    uc.bulk_update_records("p-1", "c1", [{"id": "r1", "data": {"t": 2}}])
    assert api.calls[-1][:2] == ("PATCH", "/collections/c1/records/bulk")
    uc.bulk_delete_records("p-1", "c1", ["r1", "r2"])
    assert api.calls[-1] == (
        "POST", "/collections/c1/records/bulk/delete", {"ids": ["r1", "r2"]}, "p-1",
    )


def test_hosting_routing():
    api = FakeApi()
    uc = ApiAccessUseCase(api)
    uc.deploy_to_preview("p-1", "wb1")
    assert api.calls[-1] == ("POST", "/web_baker/wb1/deploy", None, "p-1")
    uc.deploy_to_live("p-1")
    assert api.calls[-1] == ("POST", "/hosting/deploy/", None, "p-1")
    uc.delete_preview("p-1")
    assert api.calls[-1] == ("DELETE", "/preview/", None, "p-1")
    uc.delete_hosting("p-1")
    assert api.calls[-1] == ("DELETE", "/hosting/", None, "p-1")


def test_domain_and_membership_routing():
    api = FakeApi()
    uc = ApiAccessUseCase(api)
    uc.set_custom_domain("p-1", "www.example.com")
    assert api.calls[-1] == (
        "POST", "/hosting/domain/", {"hostname": "www.example.com"}, "p-1",
    )
    uc.get_domain_status("p-1", "h1")
    assert api.calls[-1] == ("GET", "/hosting/hostnames/h1", None, "p-1")
    uc.connect_user_to_project("p-1", "u9")
    assert api.calls[-1] == (
        "POST", "/project_user/",
        {"project_user": {"project_id": "p-1", "user_id": "u9"}}, "p-1",
    )
    uc.set_project_member_role("p-1", "pu1", "role1")
    assert api.calls[-1] == (
        "PUT", "/project_user/pu1/role", {"project_role_id": "role1"}, "p-1",
    )
    uc.remove_project_member("p-1", "pu1")
    assert api.calls[-1] == ("DELETE", "/project_user/pu1", None, "p-1")


def test_api_key_vault_build_routing():
    api = FakeApi()
    uc = ApiAccessUseCase(api)

    created = uc.create_api_key("p-1", "ci", permissions=["records:read"])
    method, path, body, pid = api.calls[-1]
    assert (method, path, pid) == ("POST", "/api_key/", "p-1")
    key = body["api_keys"][0]
    assert key["name"] == "ci" and key["permissions"] == ["records:read"]
    assert key["key"].startswith("kcms_") and created["key"] == key["key"]

    uc.set_env_var("p-1", "CMS_API_KEY", "secret-val", secret=True)
    assert api.calls[-1] == (
        "PUT", "/vault/CMS_API_KEY", {"kind": "secret", "value": "secret-val"}, "p-1",
    )
    uc.set_env_var("p-1", "PROJECT_ID", "p-1")
    assert api.calls[-1] == (
        "PUT", "/vault/PROJECT_ID", {"kind": "env", "value": "p-1"}, "p-1",
    )
    uc.delete_env_var("p-1", "PROJECT_ID")
    assert api.calls[-1] == ("DELETE", "/vault/PROJECT_ID", None, "p-1")

    uc.build_from_repository("p-1", "site.zip")
    assert api.calls[-1] == (
        "POST", "/hosting/build/repository/",
        {"bundle": "site.zip", "runtime": "node22", "script_file": "build.sh"}, "p-1",
    )


def test_configure_site_env_sets_key_and_project_id():
    api = FakeApi()
    out = ApiAccessUseCase(api).configure_site_env("p-1")
    # api_key create + 2 vault PUTs = 3 calls (no CMS_BASE_URL)
    assert [c[:2] for c in api.calls] == [
        ("POST", "/api_key/"),
        ("PUT", "/vault/CMS_API_KEY"),
        ("PUT", "/vault/PROJECT_ID"),
    ]
    assert api.calls[1][2] == {"kind": "secret", "value": out["api_key"]}
    assert api.calls[2][2] == {"kind": "env", "value": "p-1"}
    assert out["vars_set"] == ["CMS_API_KEY (secret)", "PROJECT_ID"]


class RoutingApi:
    """Fake that returns canned responses per (method, path) and records calls."""
    def __init__(self, responses):
        self.calls = []
        self._responses = responses  # {(method, path): response}

    def request(self, method, path, body=None, project_id=None):
        self.calls.append((method, path, body, project_id))
        return self._responses.get((method, path), {})

    def get_openapi(self):
        return {}


def test_activate_website_app_fresh_install():
    api = RoutingApi({
        ("GET", "/installations/"): {"installations": []},
        ("POST", "/installations/"): {"installation": {"id": "i1"}},
    })
    out = ApiAccessUseCase(api).activate_website_app("p-1", "editor")
    assert out == {"ok": True, "app_id": "web-baker",
                   "installation_id": "i1", "mode": "editor"}
    # listed, installed web-baker, then PATCHed the mode
    assert ("POST", "/installations/", {"app_id": "web-baker"}, "p-1") in api.calls
    assert ("PATCH", "/installations/i1", {"config": {"mode": "editor"}}, "p-1") in api.calls


def test_activate_website_app_already_installed_merges_config():
    api = RoutingApi({
        ("GET", "/installations/"): {
            "installations": [
                {"app_id": "web-baker", "id": "i9", "config": {"keep": 1}},
            ]
        },
    })
    out = ApiAccessUseCase(api).activate_website_app("p-1", "GENERATOR")
    assert out["installation_id"] == "i9" and out["mode"] == "generator"
    # no re-install; config merged (kept existing + mode)
    assert all(c[0] != "POST" for c in api.calls)
    assert ("PATCH", "/installations/i9",
            {"config": {"keep": 1, "mode": "generator"}}, "p-1") in api.calls


def test_activate_website_app_rejects_bad_mode():
    api = RoutingApi({})
    out = ApiAccessUseCase(api).activate_website_app("p-1", "nope")
    assert out["ok"] is False and api.calls == []


def test_install_app_with_config_configures():
    api = RoutingApi({
        ("POST", "/installations/"): {"installation": {"id": "i2"}},
    })
    ApiAccessUseCase(api).install_app("p-1", "buffer", {"token": "x"})
    assert ("PATCH", "/installations/i2", {"config": {"token": "x"}}, "p-1") in api.calls


def test_set_hosting_routing():
    api = FakeApi()
    uc = ApiAccessUseCase(api)
    uc.set_hosting("p-1", enabled=True, url="https://x.example.com")
    assert api.calls[-1] == (
        "PATCH", "/hosting/", {"enabled": True, "url": "https://x.example.com"}, "p-1",
    )
    uc.set_hosting("p-1", enabled=False)
    assert api.calls[-1] == ("PATCH", "/hosting/", {"enabled": False}, "p-1")
    uc.set_hosting("p-1", url="https://only-url.example.com")
    assert api.calls[-1] == (
        "PATCH", "/hosting/", {"url": "https://only-url.example.com"}, "p-1",
    )


def test_project_settings_routing():
    api = FakeApi()
    uc = ApiAccessUseCase(api)
    uc.update_project("p-1", name="New Name")
    assert api.calls[-1] == ("PATCH", "/project/p-1", {"name": "New Name"}, "p-1")
    uc.set_notifications("p-1", email="a@b.com", form_submissions=True)
    assert api.calls[-1] == (
        "PUT", "/notifications",
        {"email": "a@b.com", "form_submissions": True}, "p-1",
    )
    uc.get_notifications("p-1")
    assert api.calls[-1] == ("GET", "/notifications", None, "p-1")
    uc.set_feature_toggles("p-1", ["integration", "advisor"])
    assert api.calls[-1] == (
        "PUT", "/features", {"disabled_categories": ["integration", "advisor"]}, "p-1",
    )
    uc.get_feature_toggles("p-1")
    assert api.calls[-1] == ("GET", "/features", None, "p-1")


def test_schema_field_routing():
    api = FakeApi()
    uc = ApiAccessUseCase(api)
    uc.list_fields("p-1", "c1")
    assert api.calls[-1] == ("GET", "/collections/c1/fields", None, "p-1")
    uc.add_field("p-1", "c1", "Author", "text", required=True)
    assert api.calls[-1] == (
        "POST", "/collections/c1/fields",
        {"name": "Author", "type": "text", "required": True}, "p-1",
    )
    uc.add_field("p-1", "c1", "Status", "select", key="status", attr={"options": ["a"]})
    assert api.calls[-1] == (
        "POST", "/collections/c1/fields",
        {"name": "Status", "type": "select", "required": False,
         "key": "status", "attr": {"options": ["a"]}}, "p-1",
    )
    uc.update_field("p-1", "c1", "f9", name="Writer", required=False)
    assert api.calls[-1] == (
        "PATCH", "/collections/c1/fields/f9",
        {"name": "Writer", "required": False}, "p-1",
    )
    uc.delete_field("p-1", "c1", "f9")
    assert api.calls[-1] == ("DELETE", "/collections/c1/fields/f9", None, "p-1")


class RoutingFakeApi:
    """FakeApi that returns a canned response per (METHOD, path)."""

    def __init__(self, responses: dict):
        self.calls = []
        self._responses = responses

    def request(self, method, path, body=None, project_id=None):
        self.calls.append((method, path, body, project_id))
        return self._responses.get((method, path), {"ok": True})

    def get_openapi(self):
        return {}


def test_get_hosting_status_flags_no_build_when_history_empty():
    api = RoutingFakeApi({
        ("GET", "/web_baker/wb1/hosting_status"): {
            "status": "host_complete", "url": "https://example.com"
        },
        ("GET", "/hosting/builds/"): {"builds": []},
    })
    uc = ApiAccessUseCase(api)
    res = uc.get_hosting_status("p-1", "wb1")
    assert res["has_build"] is False
    assert res["latest_build_status"] is None
    assert res["status"] == "no_build"          # the misleading status is replaced
    assert res["host_status"] == "host_complete"  # original preserved
    assert "detail" in res


def test_get_hosting_status_keeps_status_when_build_exists():
    api = RoutingFakeApi({
        ("GET", "/web_baker/wb1/hosting_status"): {"status": "host_complete"},
        ("GET", "/hosting/builds/"): {
            "builds": [{"id": "b2", "status": "build_complete"},
                       {"id": "b1", "status": "build_error"}]
        },
    })
    uc = ApiAccessUseCase(api)
    res = uc.get_hosting_status("p-1", "wb1")
    assert res["has_build"] is True
    assert res["latest_build_status"] == "build_complete"  # newest first
    assert res["status"] == "host_complete"                # left untouched
    assert "host_status" not in res


def test_deploy_to_live_warns_without_build():
    api = RoutingFakeApi({
        ("POST", "/hosting/deploy/"): {"status": "success", "message": "sent"},
        ("GET", "/hosting/builds/"): {"builds": []},
    })
    uc = ApiAccessUseCase(api)
    res = uc.deploy_to_live("p-1")
    # Still dispatches the deploy (generator path has no managed build).
    assert ("POST", "/hosting/deploy/", None, "p-1") in api.calls
    assert res["has_build"] is False
    assert "warning" in res


def test_deploy_to_live_clean_when_build_exists():
    api = RoutingFakeApi({
        ("POST", "/hosting/deploy/"): {"status": "success"},
        ("GET", "/hosting/builds/"): {"builds": [{"id": "b1", "status": "build_complete"}]},
    })
    uc = ApiAccessUseCase(api)
    res = uc.deploy_to_live("p-1")
    assert res["has_build"] is True
    assert res["latest_build_status"] == "build_complete"
    assert "warning" not in res
