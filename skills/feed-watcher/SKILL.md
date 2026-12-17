---
name: feed-watcher
description: "Post each new entry of one RSS/Atom feed as a thumbnail card in the room, on a schedule. Use when the user wants to watch or follow a blog, channel, subreddit or release feed."
metadata:
  author: alive-engine
  version: "4.2"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Feed Watcher

Turn a single feed URL into a stream of in-thread cards: each new
entry becomes its own top-level message (thumbnail + linked title +
1-line takeaway). One **bootstrap** deployment posts the first batch
within minutes of setup; one **steady-state hourly cron** keeps the
stream flowing; an optional **wiki-accretion** companion listens on
the feed's sigil and logs each tick into a wiki at `wikis/{stem}/`.

Posting one message per entry (instead of one digest with bullets) is
deliberate: the home feed's about-card provider grabs the most recent
top-level message per thread and renders its markdown — so the
freshest entry's thumbnail surfaces on the home page automatically.

No auth, no scraping shortcuts — RSS/Atom only, fetched anonymously.

## When to Use

- _"Watch the GitHub releases feed for {repo} and tell me when something
  ships."_
- _"Subscribe to this subreddit's `.rss` and digest the top posts every
  morning."_
- _"Follow arXiv `cs.LG` new submissions; summarise the 5 best each
  weekday."_
- _"Monitor this status page's RSS and tell me when an incident opens."_

## When NOT to Use

- The source is auth-walled (private subreddit, gated newsletter, paid
  API) → ask the user to forward the email digest into a thread, or
  decline.
- The user wants a generic web-search digest tied to their persona →
  use `persona-builder`, which seeds its own digest deployment.
- The user wants a multi-step workflow (poll → branch → fan out) →
  compose with `workflow-architect`; this skill only owns one feed
  and its bootstrap/cron/wiki triplet.

## Inputs You Need

Before calling `create_deployment`, make sure you can answer:

1. **Feed URL.** Must end up resolving to RSS or Atom. If the user
   gives a homepage, look for `<link rel="alternate" type="application/rss+xml">`
   or try common suffixes (`/feed`, `/rss`, `.rss`, `/atom.xml`). If
   none of those work, ask for the explicit feed URL.

   **If the user hasn't named a source yet** (e.g. _"watch an RSS feed
   I'll share"_, _"send me a morning digest"_), don't just ask — propose
   3–5 concrete feed URLs first, biased to whatever you know about the
   user (their persona, current thread topic, prior deployments).

   **Only suggest feeds that reliably carry thumbnails** — i.e. the
   feed XML emits `<media:thumbnail>`, `<media:content medium="image">`,
   or an `<enclosure type="image/*">` on most entries. Otherwise the
   miniatures collapse to the no-thumbnail fallback and the showcase
   looks flat. Pick from this thumbnail-positive shortlist:

   - **General news (image-heavy editorial):**
     `https://www.theverge.com/rss/index.xml`,
     `https://feeds.bbci.co.uk/news/rss.xml`,
     `https://feeds.arstechnica.com/arstechnica/index`,
     `https://www.theguardian.com/world/rss`,
     `https://techcrunch.com/feed/`.
   - **YouTube channels** — every channel exposes
     `https://www.youtube.com/feeds/videos.xml?channel_id={UCxxx}`
     with `<media:thumbnail>` on every entry. Great for creators
     the user already follows.
   - **Newsletters with hero images:** Substack and Medium feeds
     (`https://{name}.substack.com/feed`,
     `https://{user}.medium.com/feed`) — both embed the post's
     featured image as `<media:content>`.
   - **Image-heavy subreddits:**
     `https://www.reddit.com/r/{sub}/.rss` for picture-driven subs
     like `r/itookapicture`, `r/EarthPorn`, `r/ArchitecturePorn`,
     `r/spaceporn` — these ship a `<media:thumbnail>` on each post.
     Text-driven subs (`r/MachineLearning`, `r/programming`) often
     don't, so don't suggest them blind.

   **Do not suggest** Hacker News (`news.ycombinator.com/rss`),
   Lobsters (`lobste.rs/rss`), arXiv listings
   (`arxiv.org/rss/{cat}`), GitHub releases atoms
   (`{repo}/releases.atom`), or status pages — they're useful
   feeds, but they ship no thumbnails and the digest renders as
   plain title bullets. If the user explicitly asks for one of
   these, set it up anyway and tell them up-front the digest will
   use the no-thumbnail fallback.

   Offer the menu as one line per item, each with a one-clause
   "why this one", then invite the user to pick or paste their
   own. This saves a round-trip versus a bare _"send me the URL"_.
2. **Cadence.** Default `0 * * * *` (top of every hour, UTC). Most
   feeds change often enough that hourly is the sweet spot — quiet
   ticks return silently (no new entries → no post), so the thread
   stays clean. For very slow-moving feeds (a quarterly newsletter,
   a status page), step down to `0 9 * * *` (daily 09:00). Never go
   below 30 minutes — RSS/Atom is not a polling-friendly protocol
   and the upstream will rate-limit.
3. **Top-N per digest.** Default 5. Cap at 10 — anything more is a
   reading-list, not a digest.
4. **Takeaway voice.** Each miniature has a one-line takeaway next
   to the title (see _Message Format — Miniatures_ below). Default
   voice: factual, ≤120 chars, no hype. If the user asks for a
   different voice (technical, snarky, etc.), fold it into the
   deployment's `instructions` after the miniature shape — the
   shape itself never changes.
5. **Wiki accretion.** Should every tick also accrete to a wiki
   at `wikis/{stem}/` (via the optional event-driven
   deployment §3c)? Default no. Turn it on when the user says "keep
   a log" or "build a knowledge base of this feed".

## Message Format — Miniatures

Each new feed entry becomes its **own top-level thread message**
(see _Phase 3 — Posting one entry per message_ below for how the
deployment emits them). Every message body is a single miniature:
a clickable thumbnail on its own line, the bold linked title, and
a one-line takeaway. Exact shape:

```markdown
[![]({thumb_url} "{title}")]({entry_url})

**[{title}]({entry_url})** — {takeaway}
```

Fallback when an entry has no thumbnail (RSS feed lacks
`<media:thumbnail>` / `<media:content>` / `<enclosure>`, or the
`og:image` lookup fails) — drop the image markdown entirely; do
**not** emit a broken `![]( )`:

```markdown
**[{title}]({entry_url})** — {takeaway}
```

Rules:

- One entry per top-level post. Never combine entries with bullets
  or `---` rules into a single message — that defeats the home
  feed's "newest top-level message becomes the card" pickup.
- Thumbnail source priority: `<media:thumbnail>` →
  `<media:content url= medium="image">` →
  `<enclosure type="image/*">` → `og:image` from the article page
  (only if cheap; one extra fetch per entry max). If none of the
  above resolve to an image URL, use the no-thumbnail fallback.
- Keep `{takeaway}` to one sentence (~120 chars). Same line as the
  title; do not put it on a new line — vertical rhythm matters
  for the home-card clip.
- No raw `<img>` HTML, no width/height attributes, no inline
  styles. The renderer constrains images to the container width
  (`max-width: 100%`); the deployment's job is just to emit clean
  markdown.

**Why per-message instead of one digest with bullets?** The home
feed's about-tab provider picks the most recent top-level message
per thread (`parent_id IS NULL`, `ORDER BY created_at DESC LIMIT
1`) and renders its full markdown body — including `<img>` — as
the card preview, then CSS-clips the card to ~200 px with a
fade-out mask. With one entry per message, that card is always the
freshest entry's miniature. With one digest message containing N
bulleted entries, the card would show truncated bullet rows
instead of a single rich thumbnail.

## Phases

Setup is three phases: **lock the feed**, **confirm shape**, **seed
deployments**. The bootstrap deployment is the showcase — it runs the
first digest end-to-end through the same machinery the cron will use,
so the user sees a live execution within minutes, not a synthesized
sample message from this turn.

### Phase 1 — Lock the feed

Fetch the URL once. Confirm it's well-formed RSS/Atom and lists at
least 1 entry. If the URL 401/403/404s or the body isn't a feed,
stop and tell the user; don't seed deployments that will silently
fail every morning. If the user gave a homepage, resolve it to a
real feed URL (link tag or common suffix) before continuing.

Pick the slug stem now: `feed-{short-name}` (e.g. `feed-the-verge`,
`feed-fastapi-releases`, `feed-arxiv-cslg`). The deployments
seeded in Phase 3 derive their slugs from this stem
(`{stem}-bootstrap`, `{stem}-digest`, and `{stem}-wiki` when opted in),
and the feed's sigil is `!{stem}-posted`. Pin slugs explicitly on every
`create_deployment` call.

### Phase 2 — Confirm shape (in one batched message)

Echo the choices back so the user can correct them in one round-trip
instead of three:

> _"Found `{feed_title}` ({n} entries, latest `{latest_title}`,
> updated {relative_time}). I'll post each new entry as its own
> top-level message (thumbnail + linked title + one-line takeaway),
> up to **5** per tick, **hourly** (top-of-hour UTC, silent on
> quiet ticks), and fire a one-shot bootstrap batch in the next
> minute — no wiki log. Reply 'go' or tell me what to change
> (cadence / top-N / takeaway voice / keep a wiki log)."_

Default top-N = 5, cadence = `0 * * * *` UTC (hourly), factual
takeaway, wiki accretion off. Don't ask four separate questions.

### Phase 3 — Seed deployments

Two deployments by default, plus an optional third if the user
opted into wiki accretion. All run as the agent of your current run,
on the room workspace's gateway (the tool has no gateway argument) —
do not pass `agent_id` unless the user explicitly asked. All attach
this skill via `skill_slugs=["feed-watcher"]`. **Always pin the `slug`
argument.**

#### Posting one entry per message

Both digest deployments below produce **N separate top-level
messages** per tick (one per new entry), not one digest with
bullets. The mechanics:

1. Sort selected entries oldest → newest. The natural RSS order is
   newest-first; reverse it.
2. For entries 1 through `N-1` (oldest → second-newest), call the
   `thread_post(content=<miniature>)` MCP tool — each call writes
   one top-level message via the standard finalization path.
3. The deployment's **own final reply** is the miniature for entry
   `N` (newest). Scheduled fires post their output as a top-level
   message, written _after_ the `thread_post` calls, making it the
   most recent — exactly what the home feed's about-card provider
   picks up.
4. Append the trailing `!{stem}-posted` sigil on its own
   line at the bottom of that final reply (it dispatches via the
   finalization node's sigil parser; the home card's fade-out
   mask hides the trailing line). Do **not** emit the sigil from a
   `thread_post` call: `thread_post` dispatches sigils too, so
   emitting it early would fire listeners for every entry before
   entry `N` lands.

If only 1 entry is selected, skip the `thread_post` loop and put
the single miniature in the final reply directly.

#### a) Bootstrap (burst)

Fires the first batch within ~60 s of creation through the same
code path as the cron, then auto-completes via `max_executions=1`.
This is what the user sees as proof the wire-up works.

```
create_deployment(
  slug="{stem}-bootstrap",
  instructions=(
    "Read `feeds/{stem}/state.json` (create with last_seen_id=null, "
    "failures=0 if missing). Fetch {feed_url}. Take the {top_n} most recent "
    "entries, sorted oldest → newest. For entries 1..N-1 call "
    "thread_post(content=<miniature>) once each, where <miniature> "
    "follows the feed-watcher skill's `Message Format — Miniatures` "
    "section (thumbnail on its own line, bold linked title + 1-line "
    "takeaway; no-thumbnail fallback when no image is available). "
    "Make this deployment's own final reply be the miniature for "
    "entry N (the newest), so the home feed picks it up as the "
    "thread's about-card. Update state.json: last_seen_id = entry N "
    "id, last_poll_at = now, failures = 0. End the final reply with "
    "one line: !{stem}-posted"
  ),
  trigger={"type": "interval", "interval_seconds": 60, "max_executions": 1},
  skill_slugs=["feed-watcher"],
)
```

#### b) Steady-state (cron)

Runs forever on the user's cadence. Identical logic to (a), but
pulls only entries newer than `last_seen_id` and posts nothing on
quiet ticks.

```
create_deployment(
  slug="{stem}-digest",
  instructions=(
    "Read `feeds/{stem}/state.json`. Fetch {feed_url}. Take entries "
    "newer than last_seen_id, capped at {top_n}, sorted oldest → "
    "newest. For entries 1..N-1 call thread_post(content=<miniature>) "
    "once each, per the feed-watcher skill's `Message Format — "
    "Miniatures` section. Make the deployment's own final reply be "
    "the miniature for entry N (the newest), so the home feed picks "
    "it up as the thread's about-card. Update state.json with "
    "last_seen_id = entry N id, last_poll_at = now, and failures = 0. "
    "End the final reply with one line: !{stem}-posted. If 0 new "
    "entries, do not post and do not call thread_post — return "
    "silently with an empty reply and leave last_seen_id untouched "
    "(reset failures to 0 if it was non-zero). "
    "If the fetch fails, post nothing and add 1 to failures in "
    "state.json; when failures reaches exactly 2, reply with one "
    "sentence on the failure and a last line: !{stem}-error."
  ),
  trigger={"type": "cron", "expression": "{cadence}", "timezone": "UTC"},
  skill_slugs=["feed-watcher"],
)
```

#### c) Wiki accretion (event-driven, opt-in)

Only seed this if the user asked for a running log. Listens on the
`!{stem}-posted` sigil emitted by (a) and (b), reads the last-N
posts on the thread, and logs them into a real wiki at
`wikis/{stem}/` that follows the **wiki-curator** layout, so the
Wiki tab renders it.

```
create_deployment(
  slug="{stem}-wiki",
  instructions=(
    "Triggered by !{stem}-posted. If `wikis/{stem}/` does not exist, "
    "scaffold it per the wiki-curator skill (AGENTS.md, index.md, "
    "log.md, raw/, pages/) with a one-paragraph scope summarising "
    "{feed_title}. Read the last {top_n} top-level messages on this "
    "thread authored by the digest deployment (the freshest "
    "miniatures). Append them as a date-stamped section to "
    "`wikis/{stem}/pages/entries.md`, keep that page listed under "
    "## Pages in index.md, and append one line to log.md. Do not "
    "post in-thread: return silently."
  ),
  trigger={"type": "event", "on": "{stem}-posted"},
  skill_slugs=["feed-watcher", "wiki-curator"],
)
```

Decoupling accretion from the digest deployments keeps each
deployment's instructions short and lets the user toggle the wiki
log on/off later by `update_deployment(status=...)` on (c) alone.

### Phase 4 — Verify + confirm

Call `list_deployments`. For each deployment row you seeded,
confirm `slug=` matches what you asked for. If wiki accretion was
opted in, confirm (c) has `trigger.on={stem}-posted`.

Reply in-thread:

> _"Watching `{feed_url}` ({cadence} UTC, `{stem}-digest`).
> Each new entry will land as its own thread post (one miniature
> per message); first batch within a minute, ongoing on the
> schedule, silent on quiet ticks. The freshest entry is what the
> home feed will surface."_

Add a sentence about (c) if seeded:

> _"Every tick is also logged in a wiki tab for this feed."_

## Sigil Contract

`feed-watcher` deployments coordinate through these one-line
sigils, written in the deployment's final reply and dispatched
through the event bus automatically (keep them out of `thread_post`
calls, which also dispatch sigils and would fire listeners early):

- `!{stem}-posted` — emitted at the end of every successful
  tick by (a) and (b), in the same final reply that carries the
  newest entry's miniature. Listeners: the wiki-accretion
  deployment (c), plus any user-defined deployments that want to
  fan out (forward to email, cross-post, etc.).
- `!{stem}-error` — emit only after **two consecutive fetch
  failures** for the same feed; surfaces the failure to the thread
  without re-posting on every tick. Listeners may include an
  ops/notification deployment.

The sigil name carries the stem, so two feeds watched in the same
room never trigger each other's listeners. No payload: listeners
read the recent top-level posts on the thread (or
`feeds/{stem}/state.json`) for content. Don't pack bullets or URLs
into the sigil line.

## Workspace Layout

```
feeds/
  {stem}/
    state.json              # { last_seen_id, last_poll_at, failures }

wikis/
  {stem}/                   # only if wiki accretion (c) was seeded
    AGENTS.md  index.md  log.md  raw/  pages/entries.md
```

`state.json` is the only persistent artifact this skill writes —
intentionally small. The digest content lives in the thread itself
(one top-level post per entry), which is the canonical timeline.

## Failure Handling (do NOT spin loops)

- **Feed fetch fails on a run.** The deployment posts nothing and
  adds 1 to `failures` in `state.json`. It emits `!{stem}-error`
  once, when `failures` reaches **two consecutive** failures, so
  the user sees it without the thread getting spammed on every tick.
- **`create_deployment` returns a slug-mismatch WARNING** (effective
  slug differs from requested), or **`update_deployment` returns
  _"No fields provided; nothing to update."_** when you clearly
  passed a field — **stop**. The backend is out of date relative to
  this skill; that is not a problem you can fix from the agent
  side. Do not retry the same call more than once.
- **Do not delete and recreate deployments.** One that already ran
  is archived, not deleted, so recreating it piles up near-duplicates.
  Don't call `delete_deployment` more than once on the same id either.
- **To retire a deployment** without losing history, use
  `update_deployment(deployment_id, status="paused")` (resumable) or
  `status="completed"` (permanent). The bootstrap deployment
  auto-completes on its own via `max_executions=1`.
- **Re-running the skill against an already-watched feed.** If
  `feeds/{stem}/state.json` exists or `list_deployments` already
  shows `{stem}-digest`, do not re-seed. Tell the user it's
  already wired and offer to tweak cadence / top-N / wiki via
  `update_deployment` instead.

## Guardrails

- One feed per deployment set. If the user wants three feeds, run
  the skill three times with three stems — don't try to multiplex.
- Never poll a feed more often than every 30 minutes. RSS/Atom is
  not a polling-friendly protocol; the upstream will rate-limit and
  the digest will be noise.
- Top-N ≤ 10. Past that, it's a reading list, not a digest.
- Refuse anything requiring auth. If the URL is gated, decline and
  suggest the user forward the email digest into a thread.
- Each deployment's instructions are its contract — keep them
  concrete and second-person ("You read…", "You write…"). Don't
  paste this whole SKILL.md into them.

## Example Sessions

> **User:** Watch the FastAPI GitHub releases for me.
>
> **Agent (Feed Watcher):** Validates
> `https://github.com/fastapi/fastapi/releases.atom`. Sees the
> atom feed ships no thumbnails, flags it up-front _("FastAPI
> releases ships no images, so each entry will render as bold
> title + takeaway rather than a thumbnail card. Proceed?")_,
> user confirms. Picks stem `feed-fastapi-releases`. On "go",
> calls `create_deployment` for `feed-fastapi-releases-bootstrap`
> (interval 60 s, max_executions=1) and `feed-fastapi-releases-digest`
> (cron `0 * * * *`), verifies, replies:
>
> > _"Watching FastAPI releases hourly (`feed-fastapi-releases-digest`).
> > First batch of recent releases landing as separate thread posts
> > within a minute; ongoing posts on the schedule, silent on quiet
> > ticks."_

> **User:** Watch an RSS feed I'll share with you and post a short
> digest of new entries each morning.
>
> **Agent (Feed Watcher), turn 1 — suggestion menu:** Doesn't stop
> at "send me the URL". Offers a thumbnail-positive starter set so
> each post will render as a real card on the home feed:
>
> > _"Happy to. If you already have one in mind, paste the URL.
> > Otherwise, four I can wire up right now (all reliably ship
> > thumbnails, so each post lands as a real card):_
> >
> > - _`https://www.theverge.com/rss/index.xml` — The Verge front page_
> > - _`https://feeds.bbci.co.uk/news/rss.xml` — BBC News_
> > - _`https://feeds.arstechnica.com/arstechnica/index` — Ars Technica_
> > - _`https://www.youtube.com/feeds/videos.xml?channel_id={UCxxx}` — any YouTube channel (give me the channel id or URL)_
> >
> > _Pick one or send your own. (HN, arXiv, and GitHub releases
> > atoms work too but ship no thumbnails — entries there render
> > as bold title + takeaway only.)"_
>
> **User:** The Verge.
>
> **Agent (Feed Watcher), turn 2 — confirm:** Validates
> `https://www.theverge.com/rss/index.xml`, confirms
> `<media:thumbnail>` on most entries, picks stem `feed-the-verge`,
> echoes the shape:
>
> > _"Found The Verge (10 entries, thumbnails on all of them).
> > Defaults: each new entry as its own top-level post (thumbnail
> > + title + 1-line takeaway), up to 5 per tick, **hourly UTC**,
> > no wiki log, bootstrap within a minute. Reply 'go' or tell me
> > what to change."_
>
> **User:** Go.
>
> **Agent (Feed Watcher), turn 3 — seed:** Calls
> `create_deployment` twice (`feed-the-verge-bootstrap` interval
> 60 s × 1 run, `feed-the-verge-digest` cron `0 * * * *`),
> verifies, replies:
>
> > _"Watching The Verge hourly (`feed-the-verge-digest`). First
> > 5 posts arriving in this thread within a minute; the freshest
> > one will surface on your home feed as a card."_
>
> ~60 s later: the bootstrap deployment runs. It sorts the latest
> 5 Verge entries oldest → newest, calls `thread_post` four
> times for entries 1–4 (each with one miniature), and emits its
> own final reply containing entry 5's miniature plus the trailing
> `!feed-the-verge-posted` sigil. The thread now has 5 new
> top-level posts; the home feed picks up entry 5 (newest) and
> renders its thumbnail as the card preview.

> **User:** Follow `r/itookapicture` and keep a running log.
>
> **Agent (Feed Watcher):** Validates
> `https://www.reddit.com/r/itookapicture/.rss`, confirms
> `<media:thumbnail>` lands on every post, picks stem
> `feed-itap`. Seeds three deployments — `feed-itap-bootstrap`
> (interval × 1), `feed-itap-digest` (cron `0 * * * *`),
> `feed-itap-wiki` (event on `feed-itap-posted`). Verifies, replies:
>
> > _"Watching r/itookapicture hourly (`feed-itap-digest`). Each
> > post lands as its own thumbnailed thread message; first batch
> > within a minute, and every tick is also logged in a wiki tab."_
>
> When the bootstrap fires, 5 picture posts land as 5 separate
> top-level messages (each a clickable thumbnail + title +
> takeaway). The final reply carries the newest one + the
> `!feed-itap-posted` sigil → `feed-itap-wiki` consumes the sigil and
> scaffolds `wikis/feed-itap/`, logging the freshest entries in
> `pages/entries.md` under today's date.
