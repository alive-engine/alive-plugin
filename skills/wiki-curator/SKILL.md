---
name: wiki-curator
description: "Create and maintain a room wiki (Wiki tab) of linked Markdown pages that deployments keep growing. Use when the user wants to start a wiki, add a source, query or lint it."
metadata:
  author: alive-engine
  version: "4.2"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Wiki Curator

A per-thread knowledge base in the style of Karpathy's "LLM Wiki": an
Obsidian-compatible folder of Markdown pages that you write, maintain, and
cross-reference. Raw sources are immutable, pages are LLM-authored, and an
index and log keep state visible to both humans and agents.

Each wiki topic is a folder inside the current thread's workspace. The UI
discovers it from disk and renders a **Wiki tab** per topic — exactly the
same pattern applets use. You create the folder; the tab appears.

On top of the folder, you seed a small set of deployments that keep the
wiki alive. These use the `create_deployment` MCP tool and are fully
parameterizable — the defaults below are suggestions, not requirements.

## When to Use

- User asks to start a new wiki (e.g. _"create a wiki about competitor
  research"_, _"make me a wiki for our product decisions"_). Scaffold the
  topic folder AND seed the four deployments — see _§Creating a Topic_.
- User asks to ingest a paper, article, thread, transcript, or arbitrary
  source into an existing wiki.
- User asks a question that should be answered from a wiki (look up first,
  write back if the answer is useful to keep).
- User asks to clean up a wiki (orphans, contradictions, staleness, missing
  cross-refs).
- A deployment fires on a sigil event (`!source`, `!ingested`) tied to this
  wiki.

## When NOT to Use

- The user wants a single-shot answer with no interest in maintaining a
  knowledge base → answer directly in chat.
- The request is about code or deployments rather than notes → use the
  relevant skill/tab.

## Directory Structure

Wiki topics live at the **thread workspace root** (your current working
directory). The UI reads them from `{thread_workspace}/wikis/` and renders
one tab per topic folder:

```
wikis/
  {topic-slug}/
    AGENTS.md     # schema / conventions for this topic (frontmatter supplies the tab title)
    index.md      # LLM-maintained catalog of pages, updated on ingest/lint
    log.md        # chronological operations log (ingest/query/lint turns)
    raw/          # immutable sources, one file per source; append-only
    pages/        # LLM-authored Markdown pages, Obsidian-compatible
      {page}.md   # use [[WikiLinks]] between pages
```

A typical topic is _"Competitor Research"_: research competitors, track
product changes, ingest public filings and articles, maintain summary pages
per competitor.

Conventions:

- `raw/` is **immutable**. Never overwrite a file you have placed in
  `raw/`; add a new dated variant (`source-2026-04-21.md`) if the content
  changes.
- `pages/*.md` are **maintained**. Rewrite freely — that is the whole point
  of a compounding wiki.
- `index.md` is the wiki's navigation map. Keep `## Pages` grouped by
  `### Theme` headings, with one bullet per page using `[[WikiLinks]]`, then
  keep `## Raw Sources` as a source catalog with markdown links into `raw/`.
  The frontend uses this structure for map and source navigation.
- Links between pages use Obsidian-style `[[target]]` or `[[target|alias]]`.
- Every page has a 1-line "intent" comment at the top, followed by the body.
- Dates in `log.md` are ISO-8601 (`2026-04-21T13:45:00Z`).

## Creating a Topic

Topic creation is two phases: **scaffold the folder**, then **seed
deployments**. Both happen in response to a request like _"Create a wiki
titled Competitor Research"_.

### Phase 1 — Scaffold the folder

1. Derive a slug from the title: lowercase, `[a-z0-9-]` only (e.g.
   `competitor-research`).
2. Create the folder skeleton under `wikis/{slug}/`:
   - `wikis/{slug}/raw/` and `wikis/{slug}/pages/` (empty directories).
   - `wikis/{slug}/AGENTS.md` — frontmatter with `title:` and `slug:` so
     the UI can show a nice tab label; a short description of the topic's
     scope in the body.
   - `wikis/{slug}/index.md` — start with `# {title} — Index`, a one-line
     description, `_Last updated: <ISO timestamp>_`, `## Pages`,
     `## Raw Sources`, and `## Quick Navigation` placeholders.
   - `wikis/{slug}/log.md` — start with `# {title} — Log` and an entry for
     the creation event (ISO-8601 timestamp).
3. Call `ws_validate_views` to confirm the UI discovers the topic.

Example `AGENTS.md` header:

```markdown
---
title: "Competitor Research"
slug: competitor-research
created_at: "2026-04-22T10:00:00Z"
---

# Competitor Research

Scope: public product launches, pricing changes, and strategic hires for
companies in our space. Source types: blog posts, SEC filings, press
releases, conference talks.
```

Example `index.md` shape:

```markdown
# Competitor Research — Index

> Compounding knowledge base tracking competitor and market changes.

_Last updated: 2026-04-23T21:05:00Z_

## Pages

### Core Concepts

- [[AI Agents]] — Definition, capability areas, enterprise vs. consumer, risks

### Provider Strategy

- [[Anthropic Strategy]] — MCP, Claude Code, distribution, partnerships

## Raw Sources

- [example-source.md](raw/example-source.md) — Title, publication date, why it matters

## Quick Navigation

- [[AI Agents]] · [[Anthropic Strategy]]
```

### Phase 2 — Seed the four suggested deployments

Call the `create_deployment` MCP tool four times. The defaults below are
**suggestions** — adjust the values to the topic's scope before calling.

All four run as the agent of your current run, on the room workspace's
gateway. Do not pass `agent_id` unless the user asked for another agent.
All four attach the wiki-curator skill via `skill_slugs=["wiki-curator"]`.

**How `!source` drives everything:** source-discovery deployments only emit
`!source <payload>` and stop. The event-driven source processor is the one
that fetches URLs, reads files/raw paths, writes `raw/`, updates `pages/`,
refreshes `index.md`, and appends `log.md`. Payloads are intentionally
free-form: a URL, a project/thread file path, an existing `wikis/{slug}/raw/`
path from the UI ingest endpoint, or a short research query. No slug wiring —
the bus fans out automatically to all active subscribers.

**Aligning bootstrap with `wiki-lint`:** every `!source` line fires its own
processor run, and each completed run emits one `!ingested`. The bootstrap
(§a) emits two sources per run, so set `threshold` (§d) to `max_executions` ×
2 (default 3 × 2 = **6**): the first lint then fires after the burst's last
**completed** ingest. The lint counter counts `!ingested`, not `!source`.

**Always pin the `slug` argument explicitly.** Slugs are human-readable
labels — they are not looked up by the platform.

#### a) Bootstrap research (burst)

Does an initial pass of research the moment the topic is created, then
stops itself after `N` runs thanks to `max_executions`.

```
create_deployment(
  slug="wiki-research-bootstrap",
  instructions=(
    "Bootstrap the `{slug}` wiki by discovering two high-signal sources for "
    "\"{title}\". Do not write `raw/`, `pages/`, `index.md`, or `log.md` in "
    "this deployment. End your reply with one line for each selected source: !source <payload>, "
    "where <payload> is the selected URL or file path for the source processor."
  ),
  trigger={
    "type": "interval",
    "interval_seconds": 60,
    "max_executions": 3,
  },
  skill_slugs=["wiki-curator"],
)
```

`max_executions` causes the deployment to auto-complete after N runs — no
cleanup needed.

#### b) Research on new source (event-driven)

Fires immediately whenever any `!source` lands on the thread — from a UI
ingest or an agent reply. Reconciles the new material into pages without
waiting for the daily cron.

```
create_deployment(
  slug="wiki-research-on-source",
  instructions=(
    "Process each `{slug}` wiki source from the event payload. Skip a payload "
    "that is another wiki's `wikis/<other-slug>/raw/` path or is off-topic for this "
    "wiki, with an empty reply. First recall what "
    "you need: read `wikis/{slug}/AGENTS.md`, `index.md`, `log.md`, and the "
    "current `raw/` filenames, wiki-curator skill. The payload may be a URL, project/thread "
    "file path, existing `wikis/{slug}/raw/` path, or research query. Normalize "
    "it into `wikis/{slug}/raw/` with a YAML frontmatter header, and reconcile findings into "
    "`wikis/{slug}/pages/` with [[WikiLinks]]. Prefer many small, heavily cross-linked pages. "
    "Prefer editing existing pages over creating new ones. Refresh `index.md`, update `log.md`, "
    "and end with one !ingested <payload> line per processed source. Do not emit !source for the same payload."
  ),
  trigger={
    "type": "event",
    "on": "source",
  },
  skill_slugs=["wiki-curator"],
)
```

#### c) Periodic research (scheduled refresh)

Background sweep regardless of new sources. Daily at 09:00 UTC is the
default; weekly (`"0 9 * * 1"`) is fine for slow-moving topics. Always set
`max_executions` (default **3** scheduled
fires; increase only if the topic needs a longer refresh window). The user can later decide to remove the max_execution limit and let it run forever.

```
create_deployment(
  slug="wiki-research-cron",
  instructions=(
    "Refresh the `{slug}` wiki by finding two recent high-signal sources for "
    "\"{title}\". Do not write `raw/`, `pages/`, `index.md`, or `log.md` in "
    "this deployment. End with one !source <payload> line per selected URL or "
    "file path, and avoid sources already represented in `index.md`."
  ),
  trigger={
    "type": "cron",
    "expression": "0 9 * * *",
    "timezone": "UTC",
    "max_executions": 3,
  },
  skill_slugs=["wiki-curator"],
)
```

#### d) Periodic lint (counter-driven)

Fires after `threshold` `!ingested` events on this thread, resetting each
time. Set `threshold` = §a `max_executions` × sources per run so the first
lint fires after the last bootstrap ingest finishes (default: **6**). After bootstrap, the
counter accumulates on each **completed** reconcile from §b, §c (via
`!source` → processor → `!ingested`), and UI ingests.

```
create_deployment(
  slug="wiki-lint",
  instructions=(
    "Lint the `{slug}` wiki: read the wiki-curator skill and check `wikis/{slug}/pages/` for orphans, "
    "contradictions, stale references, and missing cross-refs. Propose and "
    "apply fixes, bump `index.md`, append a single summary entry to `log.md`."
  ),
  trigger={
    "type": "counter",
    "on": "ingested",
    "threshold": 6,
    "reset_on_fire": True,
  },
  skill_slugs=["wiki-curator"],
)
```

### Phase 3 — Verify + confirm

After the four `create_deployment` calls, **verify once** with
`list_deployments`. For each row, check that `slug=` matches the value you
asked for (`wiki-research-bootstrap`, `wiki-research-on-source`,
`wiki-research-cron`, `wiki-lint`). Also check `wiki-research-cron` has
`max_executions` set (default 3) so the cron does not run unbounded.

Reply to the user in-thread in plain language — no slugs, no triggers, no
backticks. The user does not need to know the deployment names or the
internal event tags. Something like:

> _"Your **{title}** wiki is set up. I'll do an initial pass right now to "_
> _"get it started, then keep it growing whenever you drop in a new "_
> _"source. I'll also do a daily check-in for the next few days and "_
> _"tidy things up as pages come in. The new tab will show up on your "_
> _"next refresh."_

Adapt the wording to the wiki's topic so it feels personal, but keep the
same shape: (1) it's ready, (2) I'm starting now, (3) I'll react to new
sources you share, (4) I'll check in for a few days, (5) I'll keep it
tidy.

### Failure handling (do NOT spin loops)

If any `create_deployment` call returns a WARNING that the effective slug
differs from the one you requested, OR if `update_deployment` returns
_"No fields provided; nothing to update."_ when you clearly passed a
field, **stop**. The backend is out of date relative to this skill; that
is not a problem you can fix from the agent side.

- Do **not** retry the same call more than once.
- Do **not** delete and recreate deployments: one that already ran is
  archived, not deleted, so recreating it piles up near-duplicates.
- Do **not** call `delete_deployment` more than once on the same id.
- Post a single message in-thread explaining what you observed (the
  warning text, the current slugs from `list_deployments`), and ask the
  user whether to proceed as-is or halt.

To retire a redundant deployment without deleting it, use
`update_deployment(deployment_id, status="completed")` or `"paused"` —
this stops the scheduler and preserves execution history.

If the user asked for a different cadence, count, or asked to skip one of
the deployments, honor that instead of the defaults.

## Flows

### Source discovery

When asked to find sources, or when bootstrap/cron deployments run:

1. Read `index.md` first to avoid already-cataloged sources and to see which
   themes need support.
2. Select only high-signal payloads: URLs, file paths, or precise research
   queries.
3. Do **not** write `raw/`, `pages/`, `index.md`, or `log.md` here.
4. End with one `!source <payload>` line per selected source. The processor
   deployment owns ingestion and curation.

### Source processor

When a `!source` event fires the processor deployment:

1. Read `AGENTS.md` in the topic folder to pick up topic-specific conventions.
2. Read the event payload. Every wiki in the room hears `!source`: skip a
   payload that is another wiki's `raw/` path or off-topic for this one,
   with an empty reply. If it is a URL or external/project file, fetch or
   convert it and save a faithful markdown source into `raw/` with YAML
   frontmatter (`title`, `source_url`, `publication_date` when known,
   `ingested_at`). If it is already a `wikis/{slug}/raw/` path, read it
   directly and do not duplicate the raw file.
3. Discuss the source briefly in-thread (summary + relevance).
4. Write or update related pages in `pages/` with `[[WikiLinks]]` between them.
   Prefer editing existing pages over creating near-duplicates.
5. Refresh `index.md`: keep `## Pages` grouped by theme, add/update one
   catalog entry for every touched page, keep `## Raw Sources` linked to raw
   files, and refresh `## Quick Navigation`.
6. Append an entry to `log.md` describing the ingest.
7. End with `!ingested <payload>` on its own line. Do not emit `!source` for
   the same payload; that would recursively trigger this processor.

### Query

When asked a question:

1. Read `index.md` first — it is the fastest way to locate relevant pages.
2. Drill into the pages, citing them in-thread by their relative path.
3. If the answer is generally useful, file it back as a new or updated page
   so the next query is one hop shorter.

### Lint

When asked to lint (or when the counter-driven deployment fires):

1. List all pages. For each:
   - Check for orphans (no inbound `[[links]]`).
   - Check for contradictions with sibling pages.
   - Check for staleness (citations pointing to `raw/` that was superseded).
   - Check for missing cross-refs (page mentions a concept that has its own
     page without linking).
   - Check for **dangling wikilinks** (`[[X]]` whose `pages/X.md` does not
     exist — these appear in the UI graph as grey "no file yet" nodes).
     For each dangling target, pick the cheapest fix:
     (a) if the target is in-scope and trivially known, create a stub
     `pages/X.md` with a 1-line intent and frontmatter
     `status: stub` + `needs_research: true`, then link it into
     `index.md`;
     (b) if the target needs investigation, emit `!source research:X`
     (one event per target) so the `wiki-research-on-source` deployment
     picks it up immediately;
     (c) if the target is genuinely out-of-scope or a typo, rewrite the
     offending `[[X]]` on the source pages (fix the typo, or replace
     with plain text) rather than leaving a broken link.
2. Propose fixes, apply them, and update `index.md`, preserving the themed
   `## Pages` map and `## Raw Sources` catalog.
3. Append a single summary entry to `log.md` — include the dangling-link
   resolutions (stubbed, queued, or rewritten) so the decisions are
   auditable.

## Sigil Contract

The wiki uses the platform's `!event` sigils (see the events primitive) for
deployment coordination. Emit:

- `!source <payload>` when a source should be processed. Payload may be a URL,
  a project/thread file path, an existing `wikis/{slug}/raw/...` path, or a
  research query. Fans out to the source processor (not the counter-lint
  deployment; see `!ingested` below).
- `!ingested <payload>` after the source processor successfully normalizes and
  reconciles a source. Listeners: a downstream "notify / share" deployment,
  the counter-lint deployment (when the trigger's `on` is `ingested`), and
  any other `!ingested` subscribers.

Any other event name is inert unless a deployment listens to it. For an
ad-hoc lint, the user asks in chat and you run the Lint flow directly.
Payloads are free-form text (trimmed, one line).

**Dispatch rule:** sigils written in your reply prose are parsed and
dispatched through the event bus automatically. Write `!source <payload>` in
your reply and `wiki-research-on-source` fires. The counter-driven lint
deployment increments on `!ingested <payload>` (completed reconciles), not on
`!source` alone. The source processor should normally end with
`!ingested <payload>`, not a second `!source`.
See the `[Events]` block in your system prompt for hygiene rules that apply
to all sigil emissions on the platform.

## Guardrails

- Never delete files in `raw/`.
- Never commit large binary blobs under `pages/` — link to `raw/` instead.
- Keep per-page size under ~800 lines; split if a page grows larger.
- Prefer many small, heavily cross-linked pages over one sprawling one
- Do not write secrets (tokens, keys, PII) into the wiki; if found in a raw
  source, redact in the authored pages.
- If the user asks to "create a wiki" without enough scope to seed useful
  deployments, ask one clarifying question (audience / cadence / source
  types) before calling `create_deployment`. Seeding wrong deployments is
  cheaper to avoid than to delete.

## Example Session

> **User:** Create a wiki titled Competitor Research.
>
> **Agent (Wiki Curator):** Creates `wikis/competitor-research/` with the
> skeleton above. Calls `create_deployment` four times, pinning slugs
> `wiki-research-bootstrap`, `wiki-research-on-source`, `wiki-research-cron`,
> and `wiki-lint` (threshold 6), verifies with `list_deployments`, then
> replies in plain language:
> _"Your **Competitor Research** wiki is set up. I'm doing a first research
> pass now, I'll add anything you drop in here, check for news daily for the
> next few days, and tidy the pages as they grow. The tab shows up on your
> next refresh."_

> **User:** `!source https://arxiv.org/abs/2401.xxxxx`
>
> **Agent (`wiki-research-on-source` run):** Fetches the paper, writes
> `raw/2401-xxxxx.md`, summarises in-thread, updates 3 pages under `pages/`,
> refreshes the themed `index.md`, appends to `log.md`, and ends with
> `!ingested https://arxiv.org/abs/2401.xxxxx`.
