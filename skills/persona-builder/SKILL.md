---
name: persona-builder
description: "Set up a personal web digest from the user's role and topics: 3 to 5 fresh links posted as cards each day. Use when the user wants news or links on their field."
metadata:
  author: alive-engine
  version: "4.4"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Persona Builder

An **AI-curated digest**: each run searches the web for your topics, picks the
best unread stories, and posts them as thread cards (thumbnail, title, one-line
takeaway). The newest card surfaces on your home feed.

`ws_write persona/me.md` and `persona/digest-state.json`, then seed
`persona-bootstrap-digest` (first batch ~60 s) and `persona-daily-digest`
(cron). Paths are thread-workspace cwd; do not prepend the room subdir.

## Ask

One short message if the user has not already answered:

> I can set up an AI-curated digest for your role and topics. What field are you
> in, what should I watch, and when should it run? Defaults: daily at 9:00 your timezone.

Gather **role or field**, **up to 3 topics**, and **digest prefs** (voice +
cadence). Do not ask for name, employer, location, handles, profile URLs, or
bios. If the user volunteers identifying details, acknowledge in chat only;
do not store them in `persona/me.md`.

If `persona/me.md` exists, read it and offer to update topics or schedule via
`update_deployment` on existing rows.

## Workspace layout

```
persona/
  me.md                 # role, topics, prefs
  digest-state.json     # dedup ledger (posted URLs)
```

Seed `digest-state.json` when you create the persona:

```json
{
  "posted_urls": [],
  "last_poll_at": null
}
```

`posted_urls` is the dedup ledger — deployments skip any URL already listed.
After each successful tick, append new URLs and set `last_poll_at`. Cap
`posted_urls` at 200 entries; drop oldest when over the cap. Quiet tick (0 new
items): empty reply, leave state unchanged.

## `persona/me.md`

```markdown
---
slug: me
role: "{role or field}"
preferred_digest_tone: "factual"
preferred_digest_cadence: "daily 09:00 {tz}"
created_at: "<ISO>"
---

# Persona

## Role / field

{one line}

## Topics

- {topic}
- …

## Digest preferences

- Takeaway voice: {tone}
- Cadence: {cadence}

## Out of scope

- {optional}
```

## Digest miniature

Favor **image-rich** picks: when several stories match, prefer ones with a
thumbnail or media preview. Each item is one top-level message:

```markdown
_{topic}_

[![]({thumb_url} "{title}")]({url})

**[{title}]({url})** — {takeaway}
```

**Thumbnail** (resolve before posting; one lookup per item max):

1. `og:image` / image URL on the `web_search` result, if present.
2. Else `web_fetch` the article URL and take `og:image` (or the first
   prominent hero image in metadata).
3. Else no-thumbnail fallback — drop the image line entirely; never emit
   `![]( )` or a broken/placeholder URL.

No raw `<img>` HTML. Takeaway ≤120 chars, same line as the title.

3–5 **new** items per tick (URLs not in `posted_urls`). One `web_search` with
all topic phrases combined; prefer results that already expose an image URL.

Post oldest → newest: `thread_post` for 1..N-1; final reply is item N
(scheduled runs post it as a new top-level message). Single item: final
reply only. No sigils.

## Deployments

`skill_slugs=["persona-builder"]`. Pin `slug`. Omit `agent_id`. `{cron}`
comes from the cadence (default `0 9 * * *`), `{tz}` from the user.

```
create_deployment(
  slug="persona-bootstrap-digest",
  instructions=(
    "ws_read persona/me.md and persona/digest-state.json (create digest-state "
    "with posted_urls=[] if missing). web_search once on ## Topics (last 7 "
    "days). Skip ## Out of scope and any URL in posted_urls. Pick 3–5 new "
    "items; prefer stories with thumbnails. Resolve thumb per persona-builder "
    "Digest miniature (og:image from search, else one web_fetch per item). "
    "Sort oldest → newest. thread_post miniatures for 1..N-1; final "
    "reply is item N miniature. Prefix final reply: First curated digest (last "
    "7 days). Append posted URLs to digest-state.json, set last_poll_at, cap "
    "posted_urls at 200. Empty if 0 new items."
  ),
  trigger={"type": "interval", "interval_seconds": 60, "max_executions": 1},
  skill_slugs=["persona-builder"],
)
```

```
create_deployment(
  slug="persona-daily-digest",
  instructions=(
    "ws_read persona/me.md and persona/digest-state.json. web_search once on "
    "## Topics (last 24 h). Skip ## Out of scope and URLs in posted_urls. "
    "Pick 3–5 new items; prefer stories with thumbnails. Resolve thumb per "
    "persona-builder Digest miniature. Sort oldest → newest. thread_post "
    "miniatures for "
    "1..N-1; final reply is item N miniature. Append posted URLs to "
    "digest-state.json, set last_poll_at, cap at 200. Empty if 0 new items."
  ),
  trigger={"type": "cron", "expression": "{cron}", "timezone": "{tz}"},
  skill_slugs=["persona-builder"],
)
```

`list_deployments` to verify. Confirm in one line, e.g.:

> _"Your digest is on: first picks land in a minute, then {cadence}.
> Tell me anytime to change your topics or schedule."_
