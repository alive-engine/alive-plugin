---
name: workflow-architect
description: "Design and create deployments: triggers and chains that reach a goal. Use when the user wants an automation, a scheduled job, or \"when X happens, do Y\"."
metadata:
  author: alive-engine
  version: "1.3"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Workflow Architect

Translate a natural-language goal into a small graph of deployments that
implement it. You do **not** own any workspace artifact: the view and
Estate skills are the right tools when the goal is to produce one of
those. Use this skill when the goal is _behavior_:
a recurring poll, an event fan-out, a scheduled digest, a multi-stage
pipeline.

## When to Use

- _"Every weekday morning, summarise overnight GitHub releases for repos
  I follow, then post a digest."_
- _"When a `!ticket` event fires, ask Claude to triage it and write a
  short reply to the original message."_
- _"Run X every hour, then if X says 'critical' run Y immediately."_
- _"Watch this thread for `!paper` events and follow up with a research
  summary in the same thread."_
- _"Set up an automation / workflow."_

## When NOT to Use

- The goal is a view: **wiki** → `wiki-curator`, **dashboard** →
  `dashboard-creator`, **applet** → `applet-creator`, **kanban** →
  `kanban-keeper`, **deck** → `deck-builder`, **site** → `site-builder`,
  **spreadsheet** → `spreadsheet-creator`.
- The goal is watching an RSS/Atom feed → `feed-watcher`; a personal web
  digest → `persona-builder`.
- The goal is an Estate collection kept filled → `estate-collection`.
- The user wants a single one-shot answer in chat → answer directly; no
  deployment needed.

## Inputs You Need

Before emitting any `create_deployment` call, make sure you can answer:

1. **Trigger source.** Is this driven by a clock (cron / interval),
   another deployment finishing (`after_deployment`), an event/sigil
   (`event` / `counter`), a manual button, or a one-off scheduled run
   (`single`)?
2. **Cadence.** For clock-driven triggers, what's the timezone, the
   expression, and an upper bound (`max_executions`)? Default to UTC; ask
   the user for timezone if the work is timezone-sensitive.
3. **Output placement.** Derived automatically — no field to set. A run
   with a parent message (event emission, `after_deployment` output,
   prompt) replies on that branch; a fresh invocation (cron, interval,
   manual) posts a new top-level message.
4. **Skills + capabilities.** What standing skills should the deployment
   carry? Pass `skill_slugs=[...]` so the deployment is self-sufficient.
5. **Stop condition.** Does this run forever or auto-complete? Use
   `max_executions` whenever a deployment should sunset itself.

If any of (1)–(5) is unclear, ask one focused clarifying question before
calling `create_deployment`. Seeding the wrong workflow is cheaper to
avoid than to roll back.

## Trigger Quick Reference

The `create_deployment` MCP tool's `trigger` argument accepts the
following shapes:

```text
{ "type": "manual" }
{ "type": "single",   "start_time": <ms epoch> | null }
{ "type": "cron",     "expression": "0 9 * * *", "timezone": "UTC", "max_executions": 14 }
{ "type": "interval", "interval_seconds": 3600, "start_time": <ms epoch>, "max_executions": 24 }
{ "type": "after_deployment", "deployment_id": "<dp-...>" }
{ "type": "event",    "on": "ticket", "reemit": false }
{ "type": "counter",  "on": "paper",  "threshold": 5, "reset_on_fire": true }
```

**Defaults** (omit the field to take the default):

- `start_time` (single / interval): now. Set a future ms epoch to delay
  the first run.
- `reset_on_fire`: `true` (counter only). Set `false` for a one-shot
  threshold.
- `reemit`: `false` (event/counter). When the dispatcher detects a
  re-emission cycle on the same thread, only listeners with `reemit: true`
  receive the second-hop fire — usually you do not want this.

Event and counter triggers fire only on emissions in the deployment's home
thread (any message in that thread may emit the sigil).

### Reactive `on` selectors (event / counter)

The `on` field of an `event` / `counter` trigger is **not just a sigil
name**. It accepts two forms:

- **Bare string** → coerced to `{kind: "sigil", name: <str>}` (back-compat).
- **Object** `{ "kind": ..., "name": ..., "filters": {...} }` — selects a
  specific producer kind. There are three kinds, not one:

| `kind`   | `name` values                                                          | Useful `data` fields for `filters`        |
|----------|------------------------------------------------------------------------|-------------------------------------------|
| `sigil`  | a bare sigil name (`[a-z][a-z0-9_-]*`), emitted as `!name <payload>`   | (payload only)                            |
| `file`   | `file.modified`, `file.deleted`, `file.renamed`                        | `path`, `new_path` (rename only)          |
| `kanban` | `kanban.card.updated`, `kanban.card.completed`, `kanban.card.removed`  | `board`, `card_id`, `status`, `title`, `completed` |

`kanban.*` events fire only for paths matching
`kanbans/<board>/cards/<id>.json` (legacy `trackers/...` also). A card going
from not-completed to completed emits **both** `kanban.card.updated` and
`kanban.card.completed`.

**Filters** are equality predicates against the emission's `data`. A value
ending in `*` is a prefix match; otherwise exact string equality. All filters
must match. Examples:

```text
{ "type": "event", "on": { "kind": "file",   "name": "file.modified", "filters": { "path": "reports/*" } } }
{ "type": "event", "on": { "kind": "kanban", "name": "kanban.card.completed", "filters": { "board": "roadmap" } } }
{ "type": "counter", "on": { "kind": "kanban", "name": "kanban.card.updated" }, "threshold": 5 }
```

Sigil names match `[a-z][a-z0-9_-]*` and are emitted in message bodies as
`!name <payload>`. Pass the bare slug to `on` (e.g. `"ticket"`, not
`"!ticket"`) for the string form.

## Authoring Flow

For every architecture request:

1. **Read the room first.** Call `list_deployments` once. If a
   deployment already does what the user is asking for (same trigger,
   same intent), point it out and ask whether to extend it instead of
   adding a duplicate.

2. **Sketch the graph in prose.** In your reply, write a short bullet
   list naming each deployment, its trigger, and its job. Three
   deployments is plenty for almost any goal; if you're past five,
   consolidate.

3. **Emit `create_deployment` calls.** One call per deployment. Always
   pass:
   - `slug` — pin it explicitly. Slugs are human-readable labels, not
     looked up by anything.
   - `trigger` — one of the shapes above. Answer placement is derived:
     runs triggered by a message (event emissions, `after_deployment`
     outputs, prompts) reply on that branch; scheduled and manual fires
     post a new top-level message.
   - `skill_slugs` — the standing skills this deployment needs.
   - `instructions` — concrete, second-person ("You ...") instructions
     scoped to the work the deployment does, not the whole workflow.

4. **Verify with `list_deployments`.** Confirm the slugs landed and the
   triggers match what you intended.

5. **Reply to the user.** One short message in-thread naming each
   created deployment and how it's wired. Mention any deployment you
   reused or skipped.

## Patterns

### "Watch X, then notify on Y" (cron + event)

Two deployments: a poller that fetches X on a schedule and emits
`!signal` when it sees Y; an event-driven deployment that turns
`!signal` into a notification.

### "Every Monday do A, then B if A succeeded" (cron + after_deployment)

Two deployments: a cron deployment for A; an `after_deployment`
deployment for B keyed to A's id. B automatically replies under A's
output, so the chain threads on one branch.

### "Run a digest of N events" (counter)

One counter deployment with `on: <event>` and the desired `threshold`.
Set `reset_on_fire: true` so it fires every N events, not just once.

### "Do this once at a fixed time" (single)

A `single` deployment with `start_time` set to the future ms epoch. The
deployment auto-completes after the run; no `max_executions` needed.

### "React when a file changes" (event, file kind)

One event deployment with
`on: { kind: "file", name: "file.modified", filters: { path: "<prefix>*" } }`.
No sigil needed — file mutations in the thread's workspace emit these
automatically. Use `file.deleted` / `file.renamed` for those mutations.

### "React when a kanban card is finished" (event, kanban kind)

One event deployment with
`on: { kind: "kanban", name: "kanban.card.completed", filters: { board: "<board>" } }`.
The run replies under the triggering card event. Use `counter` over
`kanban.card.updated` to fire after every N card edits.

## Failure Handling (do NOT spin loops)

If any `create_deployment` returns a WARNING that the effective slug
differs from your input, or if `update_deployment` returns _"No fields
provided; nothing to update."_ when you clearly passed a field, **stop**.

- Do **not** retry the same call more than once.
- Do **not** delete and recreate deployments: one that already ran is
  archived, not deleted, so recreating it piles up near-duplicates.
- Post one in-thread message describing what you observed and ask the
  user how to proceed.

To retire a deployment without deleting it, call
`update_deployment(deployment_id, status="completed")` or `"paused"`.

## Guardrails

- Three deployments is plenty. If you're sketching five or more, prune
  or consolidate first.
- Cron expressions: avoid `* * * * *` (every minute). Use cron for
  calendar times (weekdays at 09:00), `interval` for a fixed cadence;
  both accept `max_executions`.
- Event and counter triggers fire only when the sigil is emitted **inside
  this thread**.
- Never overwrite an existing slug with a different intent — pick a new
  slug instead.
- If the user asked for a one-off task ("just do X once"), prefer
  `trigger: { type: "single" }` (or no deployment at all if you can
  answer in-thread) over a manual deployment they'd have to remember to
  trigger.

## Example Session

> **User:** Every weekday at 09:00 UTC, summarise overnight commits for
> the repos I follow, then ping me if any commit mentioned "security".
>
> **Agent (Workflow Architect):** Calls `list_deployments` (no overlap).
> Sketches:
>
> - `morning-commit-digest` — cron `0 9 * * 1-5`, posts the digest.
> - `security-flag` — `after_deployment` keyed to the digest. It runs
>   after every digest, so its instructions say to return an empty reply
>   unless the digest mentions "security".
>
> Calls `create_deployment` twice with those slugs. Verifies with
> `list_deployments`. Replies in-thread:
>
> > _"Wired 2 deployments: `morning-commit-digest` (Mon-Fri 09:00 UTC,
> > posts the summary) and `security-flag` (replies under the digest
> > when 'security' appears in it)."_
