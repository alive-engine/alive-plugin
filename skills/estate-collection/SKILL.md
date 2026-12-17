---
name: estate-collection
description: "Create an Estate collection that deployments keep filled. Use when the user wants decisions, rules, methods, corrections, references or a dataset collected and kept current."
metadata:
  author: alive-engine
  version: "1.3"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Estate Collection

A collection is a typed list of items in the Estate, the company's registry
of know-how. It stays filled because deployments keep adding what is new and
cleaning up what is there. A deployment can run from any room: pick the room
where the automation belongs, not a room tied to the collection. There is no
Estate workspace and no separate room for the collection.

## When to Use

- "Start a collection of our pricing decisions", "keep track of the rules we
  agree on with clients", "collect the corrections our experts make", "a
  dataset of … updated every morning".
- The user wants something recorded and kept up to date, not a one-off page.

## When NOT to Use

- A page on a subject from what the Estate already holds → **estate-brief**.
- Recording one item → `estate_upsert` into the right collection.
- A collection close to the need already exists → propose to feed it instead.

## Workflow

1. **Understand the need**, in at most two questions: what to collect (an
   example or two), where it comes from (this room, another room, a connector
   or MCP server, files, the web), how often it changes, and who should open
   it (only them, some people, everyone).
2. **Check what exists**: `estate_collections` lists the collections with
   their ids. If one is close, say so and offer to feed it.
3. **Pick a starting point**: `estate_collection_bases` (decision, rule,
   method, correction, preference, reference, dataset, or `item` for a
   blank one). Take
   the closest; its fields, sections and attributes come with it.
4. **Design the contract**: a plural business name ("Pricing decisions"), a
   one-line description of what belongs and where it comes from, and only the
   extra fields, sections or attributes that help find or filter items.
5. **Design the automations** as deployments, in whichever room suits them
   (the room where the source is read, or one of their own). A run in a room can
   read that room (`thread_messages`) and write the Estate. It cannot read
   another room, so a source that lives elsewhere (a connector, an MCP server,
   files, the web) is fetched by the run itself.
   - `ingest`: a schedule (cron, e.g. `0 7 * * 1-5`) matching the source's
     rhythm, and instructions that name where to read, what to extract, and how
     to write it (which sections, which attributes, citing the room it reads as
     a source when there is one). Instructions run later without this
     conversation: make them self-contained. When the source is a large or
     exact copy of another system (thousands of records, text that must not be
     reworded), have the run start a script rather than copy through the model.
   - `curate`: weekly by default. Merge duplicates (relate with
     `supersedes`), fill missing attributes, archive what is obsolete.
6. **Create the collection** with `estate_collection_create`: `name`, `base`,
   `description`, `spec` (the extra fields, sections, attributes, and `jobs`
   as `[{"name": "ingest", "schedule": "…", "instructions": "…"}, …]`),
   `visibility`: `private` (only the user, the default), `tenant` when the
   user wants everyone to open it, `restricted` when it is for some people
   (they share it from the collection page), and `embedding_model` when the
   default does not suit (a multilingual corpus, say): it is recorded and
   changing it later means a reindex. Do not create a room or a workspace. Then
   `create_deployment`, in the room that fits, for each job. You run them unless
   the user names another agent. If you are not in that room, say so: the
   deployments have to be created from there.
7. **Fill it once now**: add the first items you can already read (this
   room's messages, then `estate_upsert` with the new `collection_id`), so
   the collection is useful from day one.
8. **Tell the user** in plain words what the collection holds, who can open
   it, which room the automations run in, and that it is in Estate, Browse.
   Sharing with specific people is done from the collection page (Share).
   Don't mention ids, JSON or tool names.

## Guardrails

- One collection per need: never create a near duplicate.
- Only create a collection when the user asked for one.
- Never create an Estate workspace or a room whose only job is the collection.
- Keep the contract small; attributes are labels that can change (an agent,
  a client, a status), fields are facts (a date, an owner).
- Don't put secrets or personal data in instructions or items.
