# Playbook: generate a website with the Web Editor (via MCP)

Generating a website is **not** a single call. `generate_website_in_editor`
produces the pages, but a usable, buildable site needs prerequisites the console
wizard does automatically: seed collections + content, provision the build env
(the "env file"), and activate the apps that run and deploy it. Do the steps in
order — several are order-dependent.

This mirrors the console's project wizard. Optional steps are marked; do the
recommended ones unless the user says otherwise (a site with no images or blog
content looks empty).

## Ordering constraints (read first)
- **Collections (step 3) must exist before generating (step 8)** — their ids are
  passed into the generate call to wire blog/media/form into the site.
- **Apps (step 6) and the build env (step 7) must be set before generate/deploy.**
- **`enable_hosting` before `deploy_to_live`.**
- **upload_editor_site_to_repository → build_from_repository → deploy_to_live**, in that
  order. deploy_to_live without a finished build publishes nothing.

---

## 1. Create the project
`create_project(name, description?, tenant_id?)` — pass `tenant_id` to create it
directly in a tenant, or omit and `move_project` it afterward. The backend also
provisions the tenant/roles/membership.

## 2. Install the AI apps (recommended)
`install_app(project_id, "ai-text")` and `install_app(project_id, "ai-image")`.
These power in-editor/content AI and image generation.

## 3. Create the default collections (REQUIRED, before generate)
Create all three — generation wires them in by id:
- `create_collection(project_id, name="Blog", type="blog", icon="pi pi-pencil")`
- `create_collection(project_id, name="Media", type="media", icon="pi pi-image")`
- `create_collection(project_id, name="Contact form", type="form", icon="pi pi-inbox")`

The backend auto-seeds each collection's default fields. Keep the returned
collection **ids** — you need the blog/media/form ids in step 8. Add extra
fields with `add_field` only if the user asks.

## 4. Seed media images (recommended)
A site with no images looks empty. Generate images straight into the media
collection: `generate_images_to_collection(project_id, collection_id=<media id>,
prompts=[...], aspect_ratio="16:9")`. Choose prompts that fit the site's topic.

## 5. Seed blog content (recommended)
Create a few blog posts so the blog page isn't empty:
`bulk_create_records(project_id, collection_id=<blog id>, records=[...])`.
**Key each record's data by the field's `custom_key`** (not the internal `col`).
List the blog fields first (`list_fields`) to get the custom_keys; a typical blog
post sets the title/name, content (markdown), and a datetime field.

## 6. Activate the apps that run + deploy the site (REQUIRED)
Install, in this order:
- `install_app(project_id, "web-baker")` — the website app (editor/generator).
- `install_app(project_id, "preview")`
- `install_app(project_id, "builder")` — Kantan's managed build.
- `install_app(project_id, "repository")` — holds the generated-site bundle the
  Builder deploys from.

Then set the web-baker mode and enable hosting:
- `configure_app(project_id, app_id="web-baker", config={"mode": "editor"})`
  (use `"generator"` for the AI generator; for a Web Editor site use `"editor"`).
  Alternatively `activate_website_app(project_id, mode=...)` installs/activates
  web-baker and sets the mode in one call.
- `enable_hosting(project_id)`.

## 7. Provision the build env — the "env file" (REQUIRED, before generate/deploy)
The build reads these from the vault. Without them the built site can't reach the
CMS. Set:
- `set_env_var(project_id, "KANTAN_PROJECT_ID", "<project_id>", secret=False)`
- `set_env_var(project_id, "KANTAN_API_URL", "<CMS base>/v1/api", secret=False)`
- An API key, stored as a secret:
  `create_api_key(project_id, name="Website",
   permissions=["records:read","collections:read","schemas:read"],
   save_to_builder_env=true)` — `save_to_builder_env` stores it as the
  `KANTAN_API_KEY` secret without ever printing the token. (If you need a
  different var name, create the key and `set_env_var(..., secret=True)` yourself.)

There is **no `KANTAN_COLLECTION_ID`** — collection ids are passed in the generate
call (step 8), not the vault. Only check: create the API key only if the project
has none yet (`list_api_endpoints`/`create_api_key` is idempotent by name on your
side — don't mint duplicates).

## 8. Generate the website
`generate_website_in_editor(project_id, specification, media_collection_id,
blog_collection_id, form_collection_id)` — pass the collection **ids** from step 3
(not names). `specification` is plain language: site name, what the business is,
pages/tone, and the media to feature. This blocks for minutes and bills as you.

To **change an already-generated site** (rather than rebuild it), use
`edit_website_in_editor(project_id, instruction, page_path=None, block_id=None)` —
a plain-language edit run by the same AI agent; `page_path`/`block_id` optionally
scope it to one page or block. Also blocks for minutes and bills as you.

## 9. Build and deploy to the live host
A Web Editor site must be turned into a bundle and built before it can be deployed.
deploy_to_live on its own publishes nothing.
1. `upload_editor_site_to_repository(project_id)`: converts the editor site to Astro and
   stores it in the Repository as `website.zip`. Confirm it's there with
   `kantan_request("GET", "/repository/", project_id)`.
2. `build_from_repository(project_id, bundle="website.zip")`: starts a Builder build and
   returns a build_id.
3. Poll `kantan_request("GET", "/hosting/builds/", project_id)` until that build's status
   is `build_complete` (usually about 1 minute). If it fails, read
   `/hosting/builds/{build_id}/log/`.
4. `deploy_to_live(project_id)`.
5. Check: open the live URL and confirm it returns 200 (subpages use a trailing slash,
   e.g. /about/). Do not report success based only on get_hosting_status.

After editing a site with edit_website_in_editor, repeat steps 1–5 to publish the changes.

**Reporting URLs to the user:**
- **Live URL** — from `get_hosting_status`: it returns the custom hosting `url`
  if one is set, otherwise the project's **default host**
  `https://<project_id>.<host_domain>` (`is_default_url: true`). Give the user
  that `url`.
- **Preview page** — use the console app's preview PAGE
  `<app_url>/projects/<project_id>/preview` (the `preview_page` field on
  `get_hosting_status`). **Never** hand the user the internal presigned preview
  URL (`web_editor/preview_download_url`) — that's a temporary object URL the
  editor loads internally, not the preview page.

## 10. Finish
`update_project(project_id, setup_complete=true)` to mark setup done.

---

## Gaps / notes
- The MCP cannot read project **settings** (`settings.preview.enabled`,
  notification email, language). Set language/notifications via the console if
  needed; infer preview-on from whether the Preview app is installed.
- The console wizard seeds blog samples and media **optionally** (user toggles).
  Via MCP, do steps 4–5 deliberately so the generated site has real content.
- Build failures that never report back show as **"stuck"** after ~30 min, not a
  real `build_error` — re-check the build if you see that.
