---
name: deck-builder
description: "Build slide decks shown as Deck tabs: HTML slides with built-in navigation and PDF export. Use when the user asks for a presentation, pitch deck, talk or keynote."
metadata:
  author: alive-engine
  version: "2.2"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Deck Builder

A deck is pure content: a manifest JSON plus one HTML fragment per slide.
The platform ships the presentation runtime — navigation pill, keyboard and
touch controls, overview grid, theme toggle, fullscreen, progress bar,
incremental `.fragment` reveals, deep links, PDF export. Never rebuild any of
that inside a deck, and never create an `index.html` (the entry page is
synthesized by the server).

## Layout

Decks live at the thread workspace root; one Deck tab per manifest JSON:

```text
decks/{def-id}/
  {def-id}.json          # manifest
  slides/01-intro.html   # one HTML fragment per slide
  assets/                # images/fonts/media, referenced as assets/…
  deck.css               # optional deck styles
  deck.js                # optional deck script
```

`__runtime__/` is reserved for the platform — never create it.

## Manifest

```json
{
  "def": "my-deck",
  "title": "My Deck",
  "description": "Shown on the tab and feed card.",
  "theme": "light",
  "canvas": "1920x1080",
  "pdfQuality": "standard",
  "palette": { "brand": "#8438ec", "accent": "#00b5e0", "pink": "#e9479b" },
  "css": ["deck.css"],
  "js": ["deck.js"],
  "slides": [
    { "src": "slides/01-intro.html", "class": "hero", "notes": "open warm" },
    { "html": "<h2>Inline works too</h2>" },
    { "src": "slides/03-demo.html", "background": "#0b1020", "transition": "slide" }
  ]
}
```

| Field         | Required | Description                                                            |
| ------------- | -------- | ---------------------------------------------------------------------- |
| `def`         | yes      | Folder name under `decks/`, lowercase `[a-z0-9._-]`                    |
| `title`       | yes      | Tab label                                                              |
| `description` | no       | Tab + feed card subtitle                                               |
| `theme`       | no       | `light` (default) or `dark`; any other value lands on `data-theme` for a custom theme in `deck.css` |
| `canvas`      | no       | Logical slide size `WxH` in px, default `1920x1080` (authoring grid; not the PDF pixel density) |
| `pdfQuality`  | no       | PDF export density: `standard` (default, Full HD @ 100 DPI, shareable) or `retina` (4K @ 200 DPI, print/zoom) |
| `palette`     | no       | Open token map — each `key: value` becomes an inline `--deck-<kebab-key>` custom property |
| `css` / `js`  | no       | Deck-relative files loaded after the runtime                           |
| `slides[]`    | yes      | Ordered slides; each sets exactly one of `src` or `html`               |

Per-slide options: `class`, `background` (any CSS background), `transition`
(`fade` default, `slide`, `none`), `notes` (speaker notes, metadata only).

## Slides

Each slide is an HTML fragment (no `<html>`/`<head>`/`<body>`), authored on
the fixed logical canvas (default 1920×1080) and scaled to fit — use plain
px, never `100vw`/`100vh`. Fragments are JS-native: `<script>` tags execute.

- Images relative to the deck root: `<img src="assets/chart.png">`.
- The runtime gives every slide a default padding and vertical centering.
  A slide that brings its own background/padding must opt out with slide
  `class: "full"` (full-bleed: no padding, fragment fills the canvas).
- `class="fragment"` elements reveal one per Next press.
- Runtime API from `deck.js`: `window.deck` = `{ go(i), next(), prev(),
  index(), count(), el() }`; events `deck:ready` and `deck:slidechange` fire
  on `document`.
- Keep slides self-contained in the browser (no Alive cookies, localStorage,
  or private Alive API calls); external CDN assets only when essential.
- A slide that outgrows the canvas is auto-shrunk and logged as a `layout`
  error — fix it by splitting the slide or cutting content.

## Design

The runtime ships a **default design system** — font trio, type scale,
semantic `--deck-*` tokens, and named layouts (`hero`, `divider`, `stats`,
`timeline`, `split`, `compare`, `quote`, `closing`, card grids). It is a
starting point, not a requirement. Three equally valid modes:

1. **Use it as-is** — compose the named layouts; see
   [references/design-system.md](references/design-system.md) for the catalog.
2. **Restyle it** — override tokens via the manifest `palette` (preferred:
   inline properties beat every stylesheet and survive the theme toggle) or a
   `:root { --deck-*: … }` block in `deck.css`. The palette key set is open:
   unknown keys define your own `--deck-<kebab-key>` tokens.
3. **Bring your own design system** — ignore the built-in classes and style
   slides entirely from `deck.css` (or inline). The runtime only provides the
   canvas, navigation chrome, and theme plumbing. Give such slides
   `class: "full"` so the runtime's default padding doesn't frame them.

Theme rules (any mode):

- The viewer can flip light/dark at present time (`T`). Prefer tokens over
  literal colors that assume one scheme; the runtime auto-derives a flipped
  counterpart for slide `background` values and foreign `:root` tokens.
- Pin a slide or subtree with class `light` / `dark` when its scheme must
  never change (product mockups, brand slides).

## Verify (agents): call the API

After creating or editing a deck, verify it yourself — never ask the user to
open the tab:

1. `thread_summary` → read **Workspace id** (`ws-…`) and room id (`th-…`).
2. `platform_request` `POST
   /api/workspaces/{workspace_id}/threads/{thread_id}/decks/{def-id}/refresh`
   (add query `{"instance": "{def-id}.json"}` only when several manifests live
   in the folder). `422` = invalid manifest (detail says why); `200` with
   `preview_captured: true` = the deck rendered.
3. `ws_read` `.alive/deck-errors/{def-id}.log` — runtime errors and `layout`
   overflow lines land there. Fix, refresh, and re-read until it stays clean.
   An empty log after a captured refresh means the deck is healthy.

## PDF export

Built in: the runtime's Download PDF button calls
`GET …/decks/{def-id}/export.pdf` (one page per slide, all fragments
revealed). Keep slides print-friendly: no interaction-gated content.

Default `pdfQuality: "standard"` targets email/Slack sharing (~2–3 MB for a
~20-slide deck). Set `"pdfQuality": "retina"` when the recipient will zoom or
print. `canvas` only sets the logical authoring size; it does not change PDF
density.

PDF export is a per-slide raster capture. Avoid patterns that routinely look
wrong in the download:

- **No dynamic logos.** Prefer a static image (`assets/logo.png` / SVG) over
  canvas-drawn, animated, or JS-assembled marks. Anything that depends on
  runtime paint timing often lands blank, half-drawn, or wrong-size in PDF.
- **No full-slide CSS gradients as the slide background.** Solid colors (or a
  flat image) on `background` / full-bleed fills export cleanly; large
  `linear-gradient` / `radial-gradient` slide backs often band or posterize.
  Small accent gradients (e.g. `gradient-text`, buttons, thin bars) are fine.
