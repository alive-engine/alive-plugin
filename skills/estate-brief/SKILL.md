---
name: estate-brief
description: "Write a Brief tab: a short, cited page on what the Estate holds about a subject. Use when the user asks what the company already knows, decided or built about something."
metadata:
  author: alive-engine
  version: "1.4"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Estate Brief

A brief answers "what do we already know, decide or build about X?" from the
Estate, the company's registry of know-how. It is a page, not a chat answer:
it lives in the room, can be refreshed, shared, and is itself indexed by the
Estate once written.

A brief is a folder under `briefs/` at the **thread workspace root** (your
current working directory). The UI discovers it and renders a **Brief tab**.
You create the folder; the tab appears. No registration.

```
briefs/
  {slug}/
    brief.md        # the page, citing items as [1], [2]…
    sources.json    # the numbered items the page cites
```

## When to Use

- "What do we know about…", "have we already done…", "sum up our decisions
  on…", "state of the art on… in the company", "a page on…".
- Refreshing an existing brief after new items landed in the Estate.

## When NOT to Use

- A living knowledge base the team edits over time → **wiki-curator**.
- Recording one new decision, rule or correction → `estate_upsert` into the
  right collection (see `estate_collections`).
- A question the user wants answered in the chat only → search with
  `estate_search` and answer there, without writing a brief.

## Workflow

1. **Search wide.** Call `estate_search` with the subject, then with two or
   three rephrasings (synonyms, the other language the team uses, the client
   or product names involved). `estate_collections` lists the collections
   with their ids: narrow with `collection_ids` when one obviously fits
   (decisions, rules, methods, learnings, conversations, views…). Keep
   results whose score and text clearly concern the subject; drop the rest.
2. **Read before citing.** `estate_get` every item you will cite: the search
   excerpt is a passage, not the whole item. Note its collection, its rooms
   (sources of type `room`) and its relations (`supersedes` means the target
   is obsolete: cite the newer one).
3. **Write `briefs/{slug}/sources.json`**: the items in citation order.

   ```json
   [
     {
       "n": 1,
       "item_id": "itm-…",
       "title": "Bill AI credits monthly",
       "collection": "Pricing decisions",
       "rooms": [{ "id": "th-…", "title": "Pricing" }]
     }
   ]
   ```

4. **Write `briefs/{slug}/brief.md`**:

   ```markdown
   ---
   title: AI credits pricing
   subject: how we bill AI credits to members
   updated: 2026-09-27
   ---

   Two or three sentences answering the subject directly [1][2].

   ## What exists
   - Grouped bullets: decisions, rules, methods, what was built [1], [3].

   ## Where it lives
   - The rooms and collections involved, with what each holds [2].

   ## Open questions
   - What the items leave unanswered or contradictory (omit if none).
   ```

   - Write in the language of the subject, headings included.
   - Every factual sentence cites at least one `[n]` from `sources.json`.
   - Never add facts that are not in the cited items. If the Estate holds
     little, say so in one sentence and keep the brief short.
   - Keep it under ~600 words: a brief points to the items, it does not
     copy them.
5. **Tell the user** in plain language that the brief is ready in the room
   (one or two lines on what it found). Don't mention file paths or JSON.

## Slug and updates

- Slug: the subject in kebab-case, `[a-z0-9-]` only, short
  (`ai-credits-pricing`). It must equal the folder name.
- To refresh a brief, redo the searches, rewrite both files and bump
  `updated`. Keep the numbering of items that stay cited when you can.
- People edit briefs in the tab: they rewrite the text and add or remove
  sources. Read both files before a refresh and keep their wording and the
  sources they added, unless the request says otherwise. A source they add
  can come from outside the Estate. Cite it like any other and keep it as
  written; don't `estate_get` it:
  - a web page: `{"n": 4, "url": "https://…", "title": "…"}`
  - a file of the room, relative to the room's folder:
    `{"n": 5, "path": "docs/plan.pdf", "title": "plan.pdf"}` (read it if the
    refresh needs what it says)
  - any other reference: `{"n": 6, "title": "Interview with the CFO",
    "note": "November 2026"}`
- To remove a brief, rename its folder to `{slug}.deleted`.

## Guardrails

- Only cite Estate items you could read with `estate_get`, plus the sources
  people added in the tab. The Estate filters by
  the rooms you can access, so a brief never leaks what its reader could not
  see in the room anyway, provided you do not paste content from elsewhere.
- Don't store secrets or personal data beyond what the items already hold.
- If the subject is too vague to search (one generic word), ask one
  clarifying question first.
