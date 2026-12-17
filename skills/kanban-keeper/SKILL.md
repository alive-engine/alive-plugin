---
name: kanban-keeper
description: "Create and update kanban boards shown as Kanban tabs, one JSON file per card. Use when the user wants a board or a task, bug or lead tracker, or to add, move or reorganize cards."
metadata:
  author: alive-engine
  version: "1.1"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Kanban Keeper

A kanban board lives as plain JSON inside the current thread's workspace. The
UI discovers it from disk and renders a **Kanban tab** per board — exactly the
same pattern dashboards, applets, and wikis use. You create the folder; the
tab appears. No registration, no restart.

Each board is a folder under `kanbans/`. A `manifest.json` describes the
columns (lanes), and each card is its own file under `cards/`. One file per
card is deliberate: a card move rewrites a single small file, so two people
(or an agent and a human) editing different cards never collide, and the
workspace event system can react to a single card change.

## When to Use

- User asks for a kanban, board, or task/issue/lead tracker (e.g. _"give me
  a kanban to track this sprint"_, _"make a board for our bugs"_).
- User wants to track items that move through stages (Todo → Doing → Done,
  Backlog → Triage → Shipped, Inbox → Contacted → Won, …).
- User asks to add, edit, re-prioritize, or reorganize cards on an existing
  board, or to restructure its columns.

## When NOT to Use

- User wants charts, metrics, or aggregate visualizations → use
  **dashboard-creator**.
- User wants a long-form knowledge base of prose pages → use
  **wiki-curator**.
- User wants a free-form interactive web UI → use **applet-creator**.

## Directory Structure

Boards live at the **thread workspace root** (your current working
directory). The UI reads them from `{thread_workspace}/kanbans/` and
renders one tab per board folder:

```
kanbans/
  {board-slug}/
    manifest.json        # board title, columns, priority palette
    cards/
      {card-id}.json      # one file per card
```

### `manifest.json`

```json
{
  "title": "Sprint Board",
  "slug": "sprint-board",
  "groupBy": "status",
  "columns": [
    { "id": "todo", "label": "Todo" },
    { "id": "in_progress", "label": "In Progress" },
    { "id": "done", "label": "Done" }
  ],
  "priorities": [
    { "id": "low", "label": "Low" },
    { "id": "medium", "label": "Medium" },
    { "id": "high", "label": "High" },
    { "id": "urgent", "label": "Urgent" }
  ],
  "created_at": "2026-06-04T10:00:00Z"
}
```

- `title` — shown as the tab label and board heading.
- `slug` — must equal the folder name; `[a-z0-9-]` only.
- `groupBy` — the **card field** whose value selects a column. Keep it
  `"status"` unless you have a reason to group on another field.
- `columns` — ordered lanes. Each `id` is the value a card's `groupBy`
  field must hold to land in that lane; `label` is what the user sees. A
  column may carry `"archived": true` to hide it from the board while
  keeping its slot in the manifest (the UI can restore it); omit the flag
  for active lists.
- `priorities` — optional palette for the card priority chip. Omit to use
  the default low/medium/high/urgent set.

### `cards/{card-id}.json`

```json
{
  "id": "card-7f3a9c",
  "title": "Wire up OAuth callback",
  "description": "Handle the redirect, exchange the code, persist tokens.",
  "status": "in_progress",
  "priority": "high",
  "assignee": "",
  "due_date": "2026-06-10",
  "sections": [
    {
      "id": "sec-brief",
      "type": "text",
      "content": {
        "title": "Brief",
        "body": "Short Markdown notes, instructions, or acceptance criteria."
      }
    },
    {
      "id": "sec-shot",
      "type": "image",
      "content": {
        "title": "Mockup",
        "description": "Home screen",
        "path": "designs/home.png"
      }
    },
    {
      "id": "sec-spec",
      "type": "file",
      "content": {
        "title": "Spec",
        "path": "docs/spec.md"
      }
    }
  ],
  "completed": false,
  "order": 2000,
  "created_at": "2026-06-04T10:05:00Z",
  "updated_at": "2026-06-04T10:05:00Z"
}
```

- `id` — stable card id; also the filename stem (`cards/card-7f3a9c.json`).
- `title` — short card headline.
- `description` — optional Markdown body.
- `status` — **must equal one of the `columns[].id` values** in the
  manifest (this is the `groupBy` field). A value with no matching column
  falls into the first column. **This is the most common mistake: keep
  `status` in sync with the manifest's column ids.**
- `priority` — optional; one of the `priorities[].id` values.
- `assignee`, `due_date` — optional free text / ISO date.
- `sections` — optional structured card content. Each item has a `type`
  (`text`, `image`, or `file`) and a `content` object. Text uses
  `{ title?, body }`; image and file use `{ title?, description?, path }`
  where `path` is relative to the thread workspace.
- `completed` — optional boolean; when `true` the card shows a green check.
- `archived` — optional boolean; archived cards are hidden from the board
  but kept on disk (the UI can restore or delete them).
- `order` — number used to sort cards **within** a column (ascending).
  Leave gaps (1000, 2000, 3000…) so cards can be inserted between later.

## How the UI discovers and renders boards

You do **not** register a board anywhere. The thread page automatically:

1. Lists every folder under `kanbans/` and reads its `manifest.json` for
   the tab title (folder name is the fallback).
2. Reads every `cards/*.json` and groups cards by their `groupBy` field
   value into the manifest's columns, sorted by `order`.
3. Renders a draggable kanban. When a user drags a card to another column,
   the UI rewrites that one card file with the new `status` (and a new
   `order`). When a user adds or edits a card, the UI writes the card file
   directly.

So the contract is: drop a valid `manifest.json` and some `cards/*.json`
into `kanbans/{slug}/`, and a board appears. Malformed JSON files are
skipped silently.

Because the UI and you write the **same files**, anything the user does on
the board you can read back, and anything you write shows up on the board on
the next refresh. Prefer small, surgical writes (one card file at a time).

## Workflow — Creating a Board

1. Derive a slug from the title: lowercase, `[a-z0-9-]` only (e.g.
   `sprint-board`).
2. Choose columns that match the user's stages. Default to
   `Todo / In Progress / Done` if they don't specify. Give each a stable
   snake-case `id` and a human `label`.
3. Write `kanbans/{slug}/manifest.json` with the columns and (optionally) a
   priority palette.
4. Seed a handful of starter cards under `kanbans/{slug}/cards/` if the
   user described concrete work — one file each, with `status` set to a real
   column id and an ascending `order`. If there's nothing concrete to seed,
   create the manifest only; the user can add cards in the UI.
5. Call `ws_validate_views` to confirm the UI discovers the board.
6. Tell the user in plain language that the board is ready and the tab will
   appear on their next refresh. Don't mention file paths, slugs, or JSON.

## Guardrails

- Every card's `status` (or whatever `groupBy` names) **must** be one of the
  manifest's column ids. Mismatches dump cards into the first column.
- Keep one card per file; never pack an array of cards into a single file.
- Keep card `id` and its filename stem identical.
- Don't store secrets (tokens, keys, PII) in card files.
- Each board supports at most **1000 active (non-archived) cards**. The UI
  blocks new card creation above that limit; archive old cards or scaffold
  another board when a tracker outgrows one kanban.
- To remove a board, rename the folder to `{slug}.deleted` (the UI hides
  `.deleted` folders) rather than hard-deleting, matching the other kinds.
- If the user's request is too vague to choose columns, ask one clarifying
  question (what stages? what are you tracking?) before scaffolding.

## Optional — Keeping a board live

For boards that should maintain themselves, seed deployments with
`create_deployment` (see **workflow-architect**). Card writes emit native
`kanban.card.updated`, `kanban.card.completed` and `kanban.card.removed`
events (filterable by `board`, `card_id`, `status`), so a deployment can
react when a card moves or is finished; a sigil or a schedule can feed new
cards in. This is optional and not needed for a plain board the user fills
in by hand.
