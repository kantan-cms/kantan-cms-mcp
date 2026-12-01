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
    # Per-env hosting/preview domains (the frontend's VITE_HOST_DOMAIN /
    # VITE_PREVIEW_DOMAIN). A project's default live site is
    # `https://<project_id>.<host_domain>` and its viewable preview is
    # `https://<project_id>.<preview_domain>`. Optional — when unset the MCP
    # just returns whatever the backend reports (no default/preview URL).
    # e.g. prod: kantan-cms.website / kantan-cms.review
    #      dev:  kantan-cms-dev.website / kantan-cms-dev.review
    host_domain: str | None = None
    preview_domain: str | None = None

    @property
    def app_base(self) -> str:
        return f"{self.cms_base_url.rstrip('/')}/v1/app"

    def default_host_url(self, project_id: str) -> str | None:
        """The project's default live URL (used when no custom hosting URL)."""
        return f"https://{project_id}.{self.host_domain}" if self.host_domain else None

    def preview_url(self, project_id: str) -> str | None:
        """The project's viewable (front-end) preview URL — NOT the presigned
        object URL the editor loads internally."""
        d = self.preview_domain
        return f"https://{project_id}.{d}" if d else None


def load_config() -> Config:
    missing = [
        k for k in ("CMS_BASE_URL", "KANTAN_MCP_KEY") if not os.environ.get(k)
    ]
    if missing:
        raise ValueError(f"Missing environment variables: {', '.join(missing)}")
    return Config(
        cms_base_url=os.environ["CMS_BASE_URL"],
        mcp_key=os.environ["KANTAN_MCP_KEY"],
        ledger_path=os.environ.get("KANTAN_MCP_LEDGER", "kantan_mcp_ledger.json"),
        host_domain=os.environ.get("KANTAN_HOST_DOMAIN") or None,
        preview_domain=os.environ.get("KANTAN_PREVIEW_DOMAIN") or None,
    )
