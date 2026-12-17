---
name: applet-creator
description: "Build sandboxed HTML/JS applets shown as Applet tabs. Use when the user wants a custom interactive tool: widget, game, calculator, form or data app (not charts or a site)."
metadata:
  author: alive-engine
  version: "2.3"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Applet Creator

## When to Use

- User asks for a custom interactive UI, widget, or mini web app
- User wants a game, form, calculator, or other interactive HTML component
- User wants data rendering that the built-in dashboard panel types cannot express
- User asks to build a tool that runs in the browser with real-time data

## When NOT to Use

- User wants a standard data dashboard with charts/metrics → **dashboard-creator**
- User wants a whole website or landing page → **site-builder**
- User wants a slide deck → **deck-builder**
- User wants a spreadsheet or editable table of figures → **spreadsheet-creator**
- User wants a static document or report

## Directory Structure

An applet owns a single folder under `applets/` containing both its
definition (HTML, assets, scripts) **and** its instance JSON files.
There is no separate `applet-defs/` tree.

```
applets/
  {def-id}/                    # one folder per applet kind (you create this)
    index.html                 # entry point (required)
    assets/                    # optional JS, CSS, images, fonts
      app.js
      style.css
    scripts/run.*              # optional data-source script (reuses dashboard run-script)
    {instance-id}.json         # one or more instance descriptors
```

## Applet Instance (`applets/{def-id}/{instance-id}.json`)

```json
{
  "def": "live-metrics",
  "title": "Live Metrics Board",
  "entry": "index.html",
  "params": { "refreshSeconds": 10 },
  "scopes": [
    "GET /api/workspaces/{workspace_id}/files/**",
    "POST /api/workspaces/{workspace_id}/files/run-script"
  ]
}
```

| Field    | Required | Description                                                                     |
| -------- | -------- | ------------------------------------------------------------------------------- |
| `def`    | yes      | Name of the applet definition directory (sibling folder under `applets/`)       |
| `title`  | yes      | Tab label shown in the UI                                                       |
| `entry`  | no       | Entry HTML file relative to the definition directory. Defaults to `index.html`. |
| `params` | no       | Arbitrary JSON forwarded to the applet via the `alive:init` postMessage         |
| `scopes` | no       | HTTP path scopes to request (clamped server-side; see §Available Scopes)        |

## How the applet is rendered in the UI

The runner embeds your `index.html` in an iframe that is styled like a
dashboard tile: **full width of the thread content column** (no right rail on
applet tabs; the surrounding layout is `max-w-7xl` ~80rem, **not** the narrower
5xl), rounded corners, card background, and a `min-height` sized to the
remaining viewport so it always feels like a real tab. The iframe **grows past
that minimum** when your applet reports a taller height via `alive:resize` —
the main page then scrolls normally; there is no nested scrollbar.

Practical consequences:

- **The iframe already has a card background and rounded corners.** Don't
  duplicate that outer frame; your applet content sits _inside_ the tile.
- **Use a transparent `html`/`body` background** so the tile's bg-surface-card
  shows through (matches the light/dark app theme automatically):

  ```css
  html,
  body {
    background: transparent;
    color: inherit;
    margin: 0;
  }
  :root {
    color-scheme: light;
    --fg: #222;
  }
  html[data-theme="dark"] {
    color-scheme: dark;
    --fg: #e6e6e6;
  }
  body {
    font-family: system-ui, sans-serif;
    color: var(--fg);
  }
  ```

- **Drive theme from a `data-theme` attribute, not `prefers-color-scheme`.** The
  parent app has its own theme toggle that is independent of the OS setting. The
  runner forwards the active theme to the applet in two places:
  1. As a URL query param (`?theme=dark`) so a tiny inline script can apply it
     **synchronously** at parse time, avoiding a white/black flash.
  2. In the `alive:init` payload (`e.data.theme`), so live theme toggles on the
     parent propagate to the applet.
     Declare `color-scheme` per theme so the UA canvas behind your transparent
     body matches (fixes the "white box in dark mode" bug).

- **Do not force `min-height: 100vh`** on the body. The iframe already claims
  remaining viewport; if your content is short, just render it and let the
  tile background fill the rest. `alive:resize` should report the real
  content height (or the iframe's own viewport if you do want to fill it).
- **For richer applets, compose internal sections as sub-cards** the same way
  dashboard panels do:

  ```css
  .card {
    background: rgba(127, 127, 127, 0.08);
    border: 1px solid rgba(127, 127, 127, 0.2);
    border-radius: 0.75rem;
    padding: 1rem;
  }
  ```

## Writing the Applet HTML

The applet runs in a sandboxed `<iframe>`. The default sandbox is **loose**:
`allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox allow-downloads allow-modals`
(**no** `allow-same-origin`, **no** top-navigation). Links opened in a new tab
(`<a target="_blank">`, `window.open`) load as normal, unsandboxed pages. It has:

- No access to parent cookies or localStorage
- No access to the parent DOM
- Full JavaScript execution rights via `allow-scripts`
- A scoped Bearer JWT injected on load via `postMessage`

**The sandbox can be tightened by workspace policy.** Do not assume
`allow-modals` or `allow-downloads` are always present. When a workspace removes
them, `alert`/`confirm`/`prompt`/`print` become silent no-ops and direct
`<a download>`/blob downloads are blocked. The platform injects a shim that
detects suppressed modal calls and surfaces them to the user as a warning, but
the **correct** approach is to never depend on those capabilities for required
UX — use the parent-mediated `alive:notify` and `alive:download` messages below.

### postMessage contract

**Loading is fail-safe by platform design.** The server injects a host shim
into every served applet HTML document that acks the runner handshake
(`alive:ready`) and auto-reports content height (`alive:resize`) with an
`auto: true` flag, so a plain HTML page with none of the boilerplate below
still loads and sizes correctly. Your own messages (no `auto` flag) always
take precedence — once you post `alive:resize` yourself, the shim's height
reports are ignored. The shim also forwards uncaught errors, unhandled
rejections, and failed asset loads to the error log as `alive:uncaught`.

You still need the boilerplate whenever the applet uses `alive:init` data
(token, params, theme, workspaceId): the shim cannot receive those for you.

The parent handles the message types below. Send `alive:ready` as soon as
your listener is attached; the parent re-sends `alive:init` in response, so a
listener attached late still gets initialized.

| Direction       | Type                       | Purpose                                                                                                                      |
| --------------- | -------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| parent → applet | `alive:init`               | One-time setup (re-sent on theme change): `{ token, expiresAt, scopes, apiBase, workspaceId, roomSubdir, threadId, params, theme }` |
| parent → applet | `alive:token`              | Reply to a refresh request: `{ token, expiresAt }`                                                                          |
| applet → parent | `alive:ready`              | Listener attached — please send `alive:init` now                                                                            |
| applet → parent | `alive:resize`             | `{ height: <px> }` — iframe height should match content                                                                     |
| applet → parent | `alive:refresh-token`      | Ask for a fresh JWT before expiry                                                                                           |
| applet → parent | `alive:error`              | `{ message: <string> }` — surface a runtime error in the parent UI                                                          |
| applet → parent | `alive:notify`             | `{ level?: "info"\|"success"\|"warning"\|"error", message }` — transient toast above the applet                            |
| applet → parent | `alive:download`           | `{ filename, mimeType?, data, encoding?: "utf-8"\|"base64" }` — parent triggers a real browser download                    |
| applet → parent | `alive:capability-blocked` | Posted automatically by the injected shim; do not send it yourself                                                          |
| applet → parent | `alive:uncaught`           | Posted automatically by the injected shim for uncaught errors; do not send it yourself                                       |

### Boilerplate to copy into every applet

Put this **synchronous** theme script as the _first_ tag in `<head>` so the
theme attribute is applied before any body CSS evaluates (no light-mode flash):

```html
<script>
  (function () {
    var t = new URLSearchParams(location.search).get("theme");
    document.documentElement.setAttribute(
      "data-theme",
      t === "dark" ? "dark" : "light",
    );
  })();
</script>
```

The main applet script (near the end of `<body>`):

```html
<script>
  let inited = false;
  let token = null,
    apiBase = null,
    workspaceId = null,
    roomSubdir = null,
    threadId = null,
    params = {};

  function applyTheme(theme) {
    document.documentElement.setAttribute(
      "data-theme",
      theme === "dark" ? "dark" : "light",
    );
  }

  window.addEventListener("message", (e) => {
    if (e.data?.type === "alive:init") {
      applyTheme(e.data.theme); // keep in sync with parent toggles
      if (!inited) {
        inited = true;
        ({ token, apiBase, workspaceId, roomSubdir, threadId, params } = e.data);
        bootstrap();
      }
      return;
    }
    if (e.data?.type === "alive:token") {
      token = e.data.token;
    }
  });

  // Tell the parent our listener is attached.
  window.parent.postMessage({ type: "alive:ready" }, "*");

  // Report height whenever content changes so the iframe grows/shrinks to fit.
  function reportHeight() {
    const h = Math.ceil(document.documentElement.scrollHeight);
    window.parent.postMessage({ type: "alive:resize", height: h }, "*");
  }
  new ResizeObserver(reportHeight).observe(document.documentElement);
  window.addEventListener("load", reportHeight);
  document.fonts?.ready?.then(reportHeight);

  // Defensive bootstrap: one failing step must not kill the rest of the UI.
  function bootstrap() {
    const steps = [
      ["init", () => init(params)],
      // add further steps here as named functions
    ];
    for (const [name, fn] of steps) {
      try {
        fn();
      } catch (err) {
        console.error(`[applet] step "${name}" failed:`, err);
        window.parent.postMessage(
          {
            type: "alive:error",
            message: `Step ${name} failed: ${String(err?.message || err)}`,
          },
          "*",
        );
      }
    }
  }

  function init(params) {
    // your applet code here
  }
</script>
```

### User feedback and file exports (read before adding buttons)

**Never ship `alert()`/`confirm()`/`prompt()` as the implementation of a
feature.** An export button whose `onclick` is `alert('Exporting…')` is a
**fake** — it produces no file and, if the workspace tightens the sandbox, shows
nothing at all. This has shipped before and is a bug, not a placeholder.

Two rules:

1. **For messages/feedback**, use `alive:notify` (a real toast in the parent UI)
   instead of `alert()`. It works regardless of the `allow-modals` sandbox flag.

   ```javascript
   function notify(message, level = "info") {
     window.parent.postMessage({ type: "alive:notify", level, message }, "*");
   }
   ```

2. **For "Export"/"Download" buttons**, actually produce the bytes, then hand
   them to the parent with `alive:download`. The parent (never sandboxed)
   performs the browser download, so it works even when `allow-downloads` is
   off. Send UTF-8 text directly, or base64 for binary.

   ```javascript
   // Text export (CSV, JSON, Markdown, …)
   function downloadText(filename, mimeType, text) {
     window.parent.postMessage(
       { type: "alive:download", filename, mimeType, data: text, encoding: "utf-8" },
       "*",
     );
   }

   // Binary export (e.g. a PDF you built or fetched as bytes)
   function downloadBytes(filename, mimeType, uint8) {
     let bin = "";
     for (const b of uint8) bin += String.fromCharCode(b);
     window.parent.postMessage(
       { type: "alive:download", filename, mimeType, data: btoa(bin), encoding: "base64" },
       "*",
     );
   }

   // Example: export the script's rows (an array of objects) as CSV on click.
   const csvCell = (v) => {
     const s = v == null ? "" : String(v);
     return /[",\r\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s;
   };
   document.getElementById("export").addEventListener("click", async () => {
     const data = await runScript("applets/my-app/scripts/run.py");
     if (!Array.isArray(data.rows) || data.rows.length === 0) {
       notify("Nothing to export yet.", "warning");
       return;
     }
     const keys = Object.keys(data.rows[0]);
     const lines = [keys, ...data.rows.map((r) => keys.map((k) => r[k]))];
     downloadText("report.csv", "text/csv", lines.map((l) => l.map(csvCell).join(",")).join("\n"));
   });
   ```

The parent caps a single download at 50 MB and reports success/failure as a
toast. If you only need to give the user the original workspace file, you can
instead `fetch` it via the `/files/**` scope and pass its bytes to
`alive:download`.

### Calling Alive APIs

Use the token as a Bearer header. `apiBase`, `workspaceId`, `roomSubdir`, and
`threadId` all come from the `alive:init` payload — **read them from `e.data`
directly, not from `e.data.params`**. `params` is for the instance-defined
config in `applets/{def-id}/{instance-id}.json` only. The null-origin iframe
cannot use cookies, so the Bearer token is mandatory.

`apiBase` already includes the `/api` prefix, so paths are appended as
`${apiBase}/workspaces/...` (matching the URL patterns in _Available Scopes_).

**Workspace paths — two different bases. Don't conflate them.**

- **Agent tools (`ws_write`, `ws_read`, …) and `platform_request` calls with
  `query={thread_id: <tid>}`:** paths are **room-relative** (thread workspace
  root). Write `applets/{def-id}/index.html` and pass
  `script: "applets/{def-id}/scripts/run.*"`, **not**
  `{roomSubdir}/applets/...`. Prepending `roomSubdir` here doubles the subdir
  (nested folder on write, 404 on `run-script`).
- **HTTP `/files/...` endpoints called from the iframe (no `?thread_id=` query
  param):** use the `wsPath` helper below to prepend `roomSubdir` when set.
  The backend strips the prefix automatically for thread-scoped applet tokens,
  so `wsPath` works for both thread-scoped and workspace-scoped applets.

```javascript
function wsPath(rel) {
  return roomSubdir ? `${roomSubdir}/${rel}` : rel;
}

async function runScript(script, params = {}) {
  const res = await fetch(`${apiBase}/workspaces/${workspaceId}/files/run-script`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ script: wsPath(script), params }),
  });
  if (!res.ok) throw new Error(`run-script ${res.status}: ${await res.text()}`);
  return res.json();
}

async function readFile(relPath) {
  const url = `${apiBase}/workspaces/${workspaceId}/files/read?path=${encodeURIComponent(wsPath(relPath))}`;
  const res = await fetch(url, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error(`read ${res.status}`);
  // /files/read returns { path, content } JSON, not raw text.
  const data = await res.json();
  return data.content ?? "";
}
```

### `run-script` response shape (critical)

A **2xx** response only means: the process exited 0 and **stdout** was valid JSON. The shape is whatever your script printed — Alive does **not** wrap it.

Scripts may also print `{"error": "..."}` or `{}` when they fail internally. **Never** index or `.find` on a field you haven't checked; a missing key throws in the iframe and can bypass your `try`/`catch` if it fires inside a `render()` called after an `await`.

**Defensive pattern:**

- After `const data = await res.json()`, validate the keys *your* applet expects before touching them (e.g. `Array.isArray(data.items)`, `typeof data.value === "number"`). Surface `data.error` if present.
- If validation fails, show a clear in-applet error (or `alive:error`). Applet tabs are separate from the dashboard's "no panels" fallback — you get nothing for free.
- If your applet **reuses a dashboard's** `run.py`, the response will be a [`DataResult`](../dashboard-creator/SKILL.md) — guard with `Array.isArray(data.panels) && data.panels.length > 0` before reading `data.panels`. The script runs with `cwd` = its `scripts/` directory, so a path bug there breaks **both** the dashboard and any applet calling it (see [dashboard-creator](../dashboard-creator/SKILL.md) § _Working directory_).

### Minimal example `index.html`

```html
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Applet</title>
    <script>
      (function () {
        var t = new URLSearchParams(location.search).get("theme");
        document.documentElement.setAttribute(
          "data-theme",
          t === "dark" ? "dark" : "light",
        );
      })();
    </script>
    <style>
      html,
      body {
        background: transparent;
        color: inherit;
        margin: 0;
      }
      :root {
        color-scheme: light;
        --fg: #222;
      }
      html[data-theme="dark"] {
        color-scheme: dark;
        --fg: #e6e6e6;
      }
      body {
        font-family: system-ui, sans-serif;
        padding: 1rem;
        color: var(--fg);
      }

      .card {
        background: rgba(127, 127, 127, 0.08);
        border: 1px solid rgba(127, 127, 127, 0.2);
        border-radius: 0.75rem;
        padding: 1rem;
      }
      pre {
        margin: 0;
        white-space: pre-wrap;
        word-break: break-word;
      }
      button {
        margin-top: 0.5rem;
        padding: 0.4rem 0.8rem;
        border-radius: 0.375rem;
        border: 1px solid rgba(127, 127, 127, 0.3);
        background: transparent;
        color: inherit;
        cursor: pointer;
      }
      button:hover {
        background: rgba(127, 127, 127, 0.1);
      }
    </style>
  </head>
  <body>
    <div class="card">
      <h2 id="title" style="margin:0 0 .5rem 0;">Loading…</h2>
      <pre id="output"></pre>
      <button id="refresh">Refresh</button>
    </div>

    <script>
      let inited = false,
        token = null,
        apiBase = null,
        workspaceId = null,
        roomSubdir = "",
        scriptPath = null;

      // All /files/* paths are workspace-root-relative; prepend roomSubdir.
      const wsPath = (rel) => (roomSubdir ? `${roomSubdir}/${rel}` : rel);

      function applyTheme(theme) {
        document.documentElement.setAttribute(
          "data-theme",
          theme === "dark" ? "dark" : "light",
        );
      }

      window.addEventListener("message", (e) => {
        if (e.data?.type !== "alive:init") return;
        applyTheme(e.data.theme);
        if (inited) return;
        inited = true;
        token = e.data.token;
        apiBase = e.data.apiBase;
        workspaceId = e.data.workspaceId; // injected by the runner — not in params
        roomSubdir = e.data.roomSubdir ?? "";
        scriptPath = e.data.params?.scriptPath; // instance-defined config
        document.getElementById("title").textContent = document.title;
        bootstrap();
      });

      window.parent.postMessage({ type: "alive:ready" }, "*");

      function reportHeight() {
        window.parent.postMessage(
          {
            type: "alive:resize",
            height: Math.ceil(document.documentElement.scrollHeight),
          },
          "*",
        );
      }
      new ResizeObserver(reportHeight).observe(document.documentElement);
      window.addEventListener("load", reportHeight);

      function bootstrap() {
        document.getElementById("refresh").addEventListener("click", load);
        load().catch((err) => {
          window.parent.postMessage(
            { type: "alive:error", message: String(err?.message || err) },
            "*",
          );
        });
      }

      async function load() {
        const out = document.getElementById("output");
        if (!scriptPath) {
          out.textContent = "Set params.scriptPath in the instance JSON.";
          return;
        }
        out.textContent = "Running…";
        const res = await fetch(
          `${apiBase}/workspaces/${workspaceId}/files/run-script`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify({ script: wsPath(scriptPath) }),
          },
        );
        if (!res.ok)
          throw new Error(`run-script ${res.status}: ${await res.text()}`);
        out.textContent = JSON.stringify(await res.json(), null, 2);
        reportHeight();
      }
    </script>
  </body>
</html>
```

## Available Scopes

Request only the scopes you need. All scopes are clamped server-side to this allowlist:

| Scope                                                | Purpose                                                                                            |
| ---------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| `GET /api/workspaces/{workspace_id}/files/**`            | Read workspace files (list, read, download)                                                        |
| `POST /api/workspaces/{workspace_id}/files/run-script`   | Execute a workspace script and get JSON output                                                     |
| `GET /api/workspaces/{workspace_id}/applets/*/assets/**` | Fetch applet static assets (same pattern as the iframe `src` under `.../applets/{def}/assets/...`) |
| `POST /api/threads/*/deployments/*/run`                  | Launch a deployment as configured; the viewer needs execute access to its room                     |
| `GET /api/executions/ex-*`                               | Read a run the applet launched: `status`, `output`, `error`                                        |

The `{workspace_id}` placeholder is replaced with the actual workspace ID when
scopes are clamped. Specify literal scope strings in the instance JSON; the
server replaces `{workspace_id}` automatically via its allow-list logic.

### Running a deployment

An applet never holds secrets, and neither does `run-script`. For work that
needs them, launch a deployment: its runs read the deployment's own vault. The
launch returns an `execution_id`; poll that run until it ends.

```javascript
async function runDeployment(threadId, deploymentId) {
  const headers = { Authorization: `Bearer ${token}` };
  const url = `${apiBase}/threads/${threadId}/deployments/${deploymentId}/run`;
  const launched = await fetch(url, { method: "POST", headers });
  if (!launched.ok) throw new Error(`run ${launched.status}: ${await launched.text()}`);
  const { execution_id } = await launched.json();
  for (let attempt = 0; attempt < 300; attempt++) {
    await new Promise((resolve) => setTimeout(resolve, 2000));
    const res = await fetch(`${apiBase}/executions/${execution_id}`, { headers });
    if (res.status === 404) continue; // not started yet
    if (!res.ok) throw new Error(`run ${res.status}: ${await res.text()}`);
    const run = await res.json();
    if (["completed", "failed", "cancelled", "interrupted"].includes(run.status)) return run;
  }
  throw new Error("The run did not finish in time.");
}
```

A run that could not start (its deployment was paused or archived meanwhile)
never appears: the 404 lasts. `run.output` holds the reply of a completed run,
`run.error` the reason of a failed one.

## Allowed Asset Extensions

Only these file extensions are served from `applets/{def-id}/`:

`.html` `.js` `.mjs` `.css` `.json` `.svg` `.png` `.jpg` `.jpeg` `.gif` `.webp` `.woff2` `.ico` `.map`

Relative asset paths in HTML/CSS (`<script src="assets/app.js">`,
`url("assets/bg.png")`) work correctly because the browser resolves them
relative to the `index.html` URL.

## Security Notes

- The iframe runs in a **null origin**: no cookies, no localStorage shared with
  the parent, no access to the parent DOM.
- The Bearer token TTL is **15 minutes**. Build token-refresh logic for
  long-lived applets via `alive:refresh-token`.
- Never log or persist the token beyond the current session inside the applet.
- Sensitive data should come from the workspace script, not be embedded in the HTML.

## Debugging — read this first

**`.alive/applet-errors/{def_id}.log` is the source of truth for applet failures.** It lives under the thread workspace for thread-scoped applets, workspace root otherwise. The UI only shows a short string ("Applet failed to load: …"); every real diagnostic — token mint failures, handshake timeouts, thrown errors inside the iframe — gets appended here as `[<unix-ts>] [<where>] <message>`. Read it after every iteration; you do not need the user to copy anything from the browser. See [Runtime troubleshooting](#runtime-troubleshooting) for the `<where>` tags.

## Workflow

You verify and fix on your own — do not ask the user to load the tab and report back. Use the **error log** above plus **`thread_summary`** → **`platform_request`** smoke tests when the thread has a **Workspace id** (see step 5). You do not decode the MCP JWT nor ask the human for URLs.

1. Plan the applet: what data does it need, what interactions should it support?
2. Create the applet definition directory `applets/{def-id}/` and write `index.html` (and any assets under `assets/`)
3. If the applet needs dynamic data, write a `scripts/run.*` companion and run it standalone — confirm stdout is valid JSON before moving on
4. Create an instance JSON at `applets/{def-id}/{instance-id}.json`, then call `ws_validate_views` to confirm the UI discovers it
5. **Smoke-test the backend half using `platform_request`** (the call runs under your agent credential; no token minting or pasted secrets). Requires a thread with **Workspace id** in **`thread_summary`** (same UUID for `{pid}`, `{workspace_id}` in scopes, and in `platform_request` paths): use **`id=`** from the first line as `<tid>` in queries when the applet is thread-scoped, and **`Room subdir`** for `subdir` / script prefixes when relevant. Skip smoke tests only if **`thread_summary`** has no workspace (not the same as “no JWT access”).

   a. Verify the asset is served:
      ```
      platform_request GET /api/workspaces/{pid}/applets/{def-id}/assets/index.html
        query={subdir: "<roomSubdir>", thread_id: <tid>}
      ```
      Must return `status: 200` and the HTML you wrote.

   b. Replay the `run-script` call the applet will make (when the applet has a companion script):
      ```
      platform_request POST /api/workspaces/{pid}/files/run-script
        query={thread_id: <tid>}
        body={script: "applets/<def-id>/scripts/run.*", params: {}}
      ```
      (`query={thread_id: <tid>}` scopes `script` to the room root — do not prepend `<roomSubdir>/` here.)
      Must return `status: 200` with the shape your applet expects.

   A 200 on both proves the asset and script routes end-to-end. JS runtime errors inside the iframe still only appear in the error log.

6. After the user (or you) has loaded the tab once, re-read `.alive/applet-errors/{def_id}.log` for any new entries.

## Runtime troubleshooting

Host paths are redacted in `.alive/applet-errors/{def_id}.log` before writing — treat the redacted form (e.g. `workspace:/applets/foo/run.py`) as canonical. The `<where>` tag identifies the failure layer:

- **`mint`** — token mint or the runner's own fetch failed; the HTTP status is in the message.
- **`handshake`** — the entry HTML never loaded or never ran scripts (missing/renamed entry file, non-HTML entry). The injected shim acks the handshake as soon as the HTML parses, so this no longer means "you forgot the boilerplate".
- **`iframe`** — the applet itself posted `alive:error` (typically a thrown step inside `bootstrap()`).
- **`uncaught`** — the injected shim forwarded an uncaught error, unhandled rejection, or failed asset load (e.g. a 404 on `assets/app.js`). The page stays up; fix the underlying script/asset.

Also useful when the log is unhelpful:

- 401/403 from a fetch means the token lacks the scope for that path — fix the `scopes` in the instance JSON (clamped server-side to the allow-list).
- If the iframe height looks wrong, post `alive:resize` yourself with the height you want; your reports override the shim's scrollHeight-based fallback.
- If the log is empty but the user reports "Failed to fetch", the runner could not reach the sink. That signature used to mean missing null-origin CORS; applet-callable routes (`/files/**`, `/files/run-script`, `/applets/{def}/assets/**`, `/applets/{def}/errors`) now admit `Origin: null`. If it recurs, suspect a new applet-callable route added without middleware coverage — flag as a platform bug rather than rewriting the applet.
