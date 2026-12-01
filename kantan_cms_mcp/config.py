"""Runtime configuration (environment). The MCP authenticates as a single
Kantan USER via a per-user MCP key (`X-MCP-Key`) and calls the backend's
user-JWT surface (/v1/app). The key acts as that user across all their tenants,
so everything it does — tenants, projects, generation — is owned and billed to
that user. Each person who runs the MCP supplies their own key."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    cms_base_url: str  # e.g. https://api.kantan-cms.dev
    mcp_key: str  # per-user MCP key, created in the console (account → MCP)
    # Idempotency ledger file (local). Override with KANTAN_MCP_LEDGER.
    ledger_path: str = "kantan_mcp_ledger.json"
    # Per-env default-host domain (the frontend's VITE_HOST_DOMAIN): a project's
    # default live site is `https://<project_id>.<host_domain>`. Optional.
    # e.g. prod: kantan-cms.website ; dev: kantan-cms-dev.website
    host_domain: str | None = None
    # Console app base URL (e.g. https://app.kantan-cms.com). Used to build the
    # project's preview PAGE in the console. Optional.
    app_url: str | None = None

    @property
    def app_base(self) -> str:
        return f"{self.cms_base_url.rstrip('/')}/v1/app"

    def default_host_url(self, project_id: str) -> str | None:
        """The project's default live URL (used when no custom hosting URL)."""
        return f"https://{project_id}.{self.host_domain}" if self.host_domain else None

    def preview_url(self, project_id: str) -> str | None:
        """The project's preview PAGE in the console app (what the user opens to
        view the preview) — NOT the presigned object URL the editor loads."""
        base = self.app_url
        return f"{base.rstrip('/')}/projects/{project_id}/preview" if base else None


def load_config() -> Config:
    missing = [
        k for k in ("CMS_BASE_URL", "KANTAN_MCP_KEY") if not os.environ.get(k)
    ]
    if missing:
        raise ValueError(f"Missing environment variables: {', '.join(missing)}")
    cms_base_url = os.environ["CMS_BASE_URL"]
    host_domain, app_url = _default_domains(cms_base_url)
    return Config(
        cms_base_url=cms_base_url,
        mcp_key=os.environ["KANTAN_MCP_KEY"],
        ledger_path=os.environ.get("KANTAN_MCP_LEDGER", "kantan_mcp_ledger.json"),
        # Explicit env wins; otherwise fall back to the known per-env domains
        # derived from the CMS base URL, so hosting/preview URLs work without
        # extra configuration.
        host_domain=os.environ.get("KANTAN_HOST_DOMAIN") or host_domain,
        app_url=os.environ.get("KANTAN_APP_URL") or app_url,
    )


def _default_domains(cms_base_url: str) -> tuple[str | None, str | None]:
    """(host_domain, app_url) inferred from the CMS base URL for the standard
    prod/dev deployments. Returns (None, None) for anything unrecognized —
    callers then rely on the KANTAN_HOST_DOMAIN / KANTAN_APP_URL env vars."""
    u = cms_base_url.lower()
    if "api.kantan-cms.com" in u:  # prod
        return "kantan-cms.website", "https://app.kantan-cms.com"
    if "kantan-cms.dev" in u or "api-dev.kantan-cms.com" in u:  # dev
        # Host domain is known; the dev console URL isn't, so leave app_url to
        # KANTAN_APP_URL (preview page is skipped until it's set).
        return "kantan-cms-dev.website", None
    return None, None
