---
name: site-builder
description: "Build full websites shown as Site tabs, from hand-written HTML or a linked repo. Use when the user asks for a website, landing page, docs site, portfolio or microsite."
metadata:
  author: alive-engine
  version: "1.3"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Site Builder

Use this skill when the user wants a whole website: a landing page, docs site,
portfolio, microsite, product page, or any full-page web preview that should
open as its own Site tab. Use `applet-creator` instead for compact tools,
widgets, charts, calculators, or interactive browser apps that need Alive API
tokens and the applet postMessage contract, and `deck-builder` for slide decks.

## Two modes

### 1. Static site (hand-authored HTML)

Author HTML/CSS/JS directly under `sites/{def-id}/`. Good for landing pages,
docs, and microsites with no build step.

### 2. Linked repo (source + build + preview sync)

Keep a **source repo** elsewhere in the room workspace (e.g. `my-app/`) and a
**preview folder** under `sites/{def-id}/` that Alive serves. The Site tab
**Rebuild** button (or `POST …/sites/{def-id}/rebuild`) runs `build` inside
`source/` and copies `output/` into `sites/{def-id}/`, preserving `*.json`
instance files.

```text
{thread_workspace}/
  my-app/                    ← source repo (git clone, agent edits)
    package.json
    src/
    build/                   ← build output (not served directly)
  sites/
    my-app/
      my-app.json            ← instance descriptor (required)
      index.html             ← synced from build/ on Rebuild
      _app/ …                ← synced static assets
```

Do **not** duplicate the whole repo into `sites/`. Only the **built static
output** belongs there. Edit sources in `my-app/`; run **Rebuild** to refresh
the preview.

## Directory structure (static + linked)

Sites live at the thread workspace root. The UI reads
`{thread_workspace}/sites/` and renders one **Site tab** per instance JSON:

```text
sites/
  {def-id}/
    index.html               # preview entry (hand-authored or synced)
    assets/                  # optional local assets (static mode)
    {instance-id}.json       # tab descriptor — keep this file on Rebuild
```

There is no separate `site-defs/` tree. Instance JSON files live beside the
preview artifacts they describe.

### What becomes a tab

A JSON file under `sites/{def-id}/` becomes a **Site tab only when it declares a
non-empty `def`** (the instance descriptor below). Any other `*.json` you keep
in that folder — data files, config, a build tool's `manifest.json` — is ignored
by the tab list as long as it has no `def`. Do **not** add a `def` field to
auxiliary JSON, or it will spawn an extra empty tab. Keep one instance JSON per
site you want surfaced.

## Site instance JSON

### Static site (minimal)

```json
{
  "def": "product-launch",
  "title": "Product Launch Site",
  "description": "A full landing page for the launch campaign.",
  "entry": "index.html"
}
```

### Linked repo (recommended for SvelteKit, Vite, Next static export, etc.)

```json
{
  "def": "my-app",
  "title": "My App",
  "description": "Web app built from the room source repo.",
  "entry": "index.html",
  "source": "my-app",
  "build": "npm install && npm run build",
  "output": "build"
}
```

> **Use `npm` for the build command, not `pnpm`.** pnpm blocks dependency build
> scripts (esbuild, etc.) behind an interactive `pnpm approve-builds` prompt
> (`ERR_PNPM_IGNORED_BUILDS`) that cannot be cleared non-interactively under
> pnpm 11 (Corepack's default). npm does not gate build scripts, so
> `npm install && npm run build` builds SvelteKit/Vite/esbuild projects
> reliably in the sandbox. Commit a `package-lock.json` (run `npm install`
> once in the source repo).

| Field         | Required | Description                                                                 |
| ------------- | -------- | ----------------------------------------------------------------------------- |
| `def`         | yes      | Folder name under `sites/` **and** preview id in URLs                       |
| `title`       | yes      | Tab label in the UI                                                           |
| `description` | no       | Shown below the tab actions                                                   |
| `entry`       | no       | Entry HTML under `sites/{def}/` (default `index.html`)                        |
| `source`      | linked   | Thread-relative source folder (e.g. `my-app`) — **not** under `sites/` |
| `build`       | linked   | Shell command run **inside** `source/` (may use `&&`)                         |
| `output`      | linked   | Build output folder **relative to `source`** (e.g. `build`, `dist`)           |

Rules for linked sites:

- `source`, `build`, and `output` must all be set or all omitted.
- `source` is relative to the **thread workspace root** (same as Files tab paths).
- `output` is relative to **`source`** — it is the build tool's output dir as
  emitted from the repo root. For SvelteKit `adapter-static` / Vite, that is
  usually `build` or `dist`. The synced files come from `{source}/{output}`.
- `source` must **not** point inside `sites/{def}/`.
- Initial setup: clone/create the repo, write the instance JSON, then trigger
  **one rebuild via the API** (below) to populate `sites/{def}/` before
  expecting the Site tab to load.

### Rebuilding (agents): call the API, never copy by hand

The rebuild endpoint runs `build` inside `source/` **server-side** (in the
workspace sandbox), syncs `{source}/{output}` into `sites/{def-id}/` preserving
the instance `*.json`, and captures a fresh preview screenshot for the feed
card. **Do not** run the build yourself and `cp build/* sites/{def}/` — a manual
copy skips the staging-safe sync, the screenshot, and the feed refresh, and is
the most common cause of broken or preview-less linked sites.

Trigger it with the `platform_request` tool — no token minting, it is already
scoped to this room's workspace:

1. Call `thread_summary` and read **Workspace id** (`ws-…`) and the room id
   (`th-…`) from the output.
2. Call `platform_request` with:
   - `method`: `POST`
   - `path`: `/api/workspaces/{workspace_id}/threads/{thread_id}/sites/{def-id}/rebuild`
   - `query`: `{"instance": "{def-id}.json"}` **only** when several instance
     JSON files live under `sites/{def-id}/`
3. Success returns `{files_copied, preview_captured, ...}`. A `422` means the
   build failed — read `build_stderr`/`build_stdout` in the body, fix the
   source, and retry. Never fall back to a manual copy.

The build runs non-interactively in an isolated sandbox (`CI=true`), so use
`"build": "npm install && npm run build"` (see the npm note above — pnpm gates
build scripts and is unreliable here). Keep the `build` command
non-interactive (no prompts, no `-i`). Requires **write** on the thread; the
command is checked against the workspace `permissions.json`.

## Authoring rules

- Build a complete page, not a widget. The embedded tab is a preview; standalone
  mode opens the same site full-height under the action bar.
- **Static mode:** keep links/assets relative (`assets/style.css`) when possible.
- **Linked mode:** edit the source repo; never hand-edit synced files in
  `sites/{def}/` except the instance JSON — they are overwritten on Rebuild.
- Keep the site self-contained in the browser. Do not rely on Alive cookies,
  localStorage, or private Alive API endpoints inside the site HTML.
- External CDN assets only when essential; prefer local/static output.
- Make pages responsive. Avoid overflowing buttons, cards, or nav labels.

### Client-side routing (read this if the site has multiple "pages")

The site is **not** served from `/`. In a room it loads inside an iframe from a
deep, authenticated mount path like
`/api/projects/{ws}/threads/{th}/sites/{def}/assets/index.html`. This is the
single most common cause of a site that "works locally" but shows a blank page
or its own "not found" view inside Alive:

- **Path-based / History API routers break.** A router that reads
  `location.pathname` and matches `/`, `/incidents`, `/workflow` sees the long
  mount path instead and falls through to its 404 page. `pushState('/incidents')`
  also navigates the **top-level app**, not the site.
- **Use hash routing instead** (`#/incidents`, `#/workflow`). The hash is
  untouched by the mount path and works identically locally and in Alive.
- If you must build paths, the platform injects the mount base as
  **`window.__ALIVE_SITE_BASE__`** (e.g. `"/api/projects/.../sites/{def}/assets/"`)
  into every served page. Resolve links/routes against it instead of assuming
  the document is at the origin root.
- Keep asset references relative (`assets/app.js`) or root-relative
  (`/assets/app.js`) — both are rewritten to the mount automatically. It is only
  **navigation/routing** logic you must make mount-aware.
- Hash-router code in `.js` files (`split("/")`, `"/step/" + id`, route
  segments without file extensions) is left untouched by the asset rewriter.
  Root-relative **asset** strings in JS (paths with extensions like
  `"/assets/data.json"`) are still rewritten to the mount.

## Creating a static site

1. Derive a def id: lowercase `[a-z0-9-]` (e.g. `product-launch`).
2. Create `sites/{def-id}/index.html` and assets.
3. Create `sites/{def-id}/{def-id}.json` with the instance fields above.
4. Call `ws_validate_views` to confirm the UI discovers the site.

## Creating a linked site

1. Clone or scaffold the source repo at `{thread_workspace}/{name}/` (e.g.
   `my-app/`).
2. Ensure the project builds to a static folder (`build/`, `dist/`, etc.).
3. Create `sites/{def-id}/` with `{def-id}.json` using `source`, `build`,
   `output`, `entry`.
4. Trigger one rebuild via the API (see "Rebuilding (agents)" above) to sync the
   preview files and capture the first screenshot. Do not build + copy by hand.
5. Open the Site tab; the user can hit **Refresh** if the iframe was already open.

## Refining a linked site

1. Edit source files under `{source}/` (e.g. `src/routes/+page.svelte`).
2. Trigger a rebuild via the API (see "Rebuilding (agents)" above). The UI
   **Rebuild** button does the same thing for the user.
3. Update `title` / `description` in the instance JSON if metadata changed.

## Refining a static site

Edit HTML/CSS/JS under `sites/{def-id}/` directly. Update the instance JSON when
renaming the tab or changing `entry`.

## Debugging — read this first

**`.alive/site-errors/{def_id}.log` is the source of truth for site runtime
failures.** It lives under the thread workspace for thread-scoped sites,
workspace root otherwise. A site can fail silently: the build succeeds, the
iframe loads, but an uncaught error, a failed asset load, or the site's own
"not found" view leaves the page broken with nothing the user can copy. The
platform injects a tiny shim into every served page that forwards those failures
here as `[<unix-ts>] [<where>] <message>`. Read this file after the user (or you)
loads the tab once — you do not need the browser console.

`<where>` tags:

- **`runtime`** — an uncaught JS error (message + source location).
- **`asset`** — a script/stylesheet/image/font failed to load (often a wrong
  path; remember assets resolve against the deep mount, not `/`).
- **`promise`** — an unhandled promise rejection.
- **`routing`** — an Alive room-tab token (e.g. `kanban:slug`) reached the
  site's own URL (hash/query). The site router can't match it and silently
  renders its not-found/empty view. Fix: route on the hash (or
  `window.__ALIVE_SITE_BASE__`) and ignore segments you don't recognize instead
  of showing a 404 (see "Client-side routing" above).
- **`blank`** — the iframe loaded but the page painted nothing visible (no text,
  no media). Usually a wrong mount path or a script that threw before first
  paint. Check that routing/asset logic is mount-aware.

Host paths are redacted before writing — treat the redacted form (e.g.
`workspace:/sites/foo/app.js`) as canonical. The log is capped at ~64 KiB;
oldest lines are dropped. The shim catches both hard errors and the two silent
failures above, so an **empty log after a load** is a strong signal the site
actually rendered its intended content — if it still looks wrong, the problem is
in the site's own view logic, not loading/routing.
