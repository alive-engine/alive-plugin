---
name: alive-connector
description: "Maps the Alive tool names used by the other Alive skills to the Alive MCP server. Use when an Alive skill names a tool such as ws_write, thread_post or create_deployment."
metadata:
  author: alive-engine
  version: "1.0"
---

# Alive connector

The Alive skills in this plugin were written for agents that run inside Alive. You reach the same platform through the `alive` MCP server. Read this before following any other Alive skill, and translate its tool calls with the table below.

## Two kinds of instructions

- **Calls you make yourself**: translate them with the table.
- **Text you write for Alive to run**: deployment instructions, applet code and posts that carry sigils. Agents inside Alive run that text, so keep the internal tool names (`thread_post`, `ws_write`, …) exactly as the skill writes them.

## Find the room

Inside Alive, tools act on the current room. Over MCP, pass its id as `thread_id` (`th-…`). Take it from a room link the user pastes (`/rooms/{thread_id}`), or find it with `rooms_read` `list`. `api_read` with route `/api/v1/threads/{thread_id}` returns the room's `workspace_id`.

Room file paths are relative to the room folder, the `/room` that skills mention. Pass `workspace_id` instead of `thread_id` to work at the workspace root.

## Tool map

| Inside Alive | Over the Alive MCP server |
| --- | --- |
| `ws_ls`, `ws_read`, glob, grep | `files_read` with `action` `ls`, `read`, `glob` or `grep` |
| `ws_write`, `ws_edit` | `files_write` `write`, or `edit` with `old_string` and `new_string` |
| Binary or large files | `files_write` `upload_url` then `curl -T`, or `files_read` `download_url` then a direct fetch |
| `thread_summary` | `rooms_read` `summary` |
| `thread_messages` | `rooms_read` `messages` or `search` |
| `thread_post`, `thread_annotate` | `rooms_post` `post` or `annotate`. Sigils such as `!digest` in a post fire event triggers as they do inside Alive. |
| `list_deployments`, `get_deployment` | `api_read` with route `/api/v1/threads/{thread_id}/deployments` |
| `create_deployment` | `api_write` `POST /api/v1/threads/{thread_id}/deployments`. The body requires `agent_id` and lists skills by name under `skills` (not `skill_slugs`). |
| `update_deployment` | `api_write` `PATCH /api/v1/threads/{thread_id}/deployments/{deployment_id}`. There is no `status` field: send the trigger `{"type": "manual"}` to stop automatic runs. |
| Run a deployment or an agent | `runs_write` `start` with `thread_id` and `deployment_id` or `agent_id`, then `runs_read` `status` |
| `estate_search`, `estate_get`, `estate_browse`, `estate_describe` | `estate_read` `search`, `get`, `browse`, `describe` |
| `estate_upsert`, `estate_relate`, `estate_archive`, `estate_collection_create`, `estate_collection_update`, `estate_collection_archive` | `estate_write` `upsert`, `relate`, `archive`, `collection_create`, `collection_update`, `collection_archive` |
| Deck checks and renders | `deck_read` `check`, `render` or `export_pdf`; `deck_write` with `save_to` to keep the file in the room |
| Agent configuration | `agents_read`, `agents_write` |
| `web_search`, `web_fetch` | Your own web tools |
| `ws_bash` | No shell runs in the room. Use your own shell on local copies, then write the results with `files_write`. |

Call `api_docs` with a route for its exact body. Use the agent ids from `agents_read` `list` or from the deployments in `rooms_read` `summary`.

## Steps that only run inside Alive

`ws_validate_views`, `delete_deployment`, pausing or archiving a deployment, `estate_collections`, `estate_collection_bases` and `platform_request` calls (site rebuilds, deck refreshes, applet smoke tests) have no MCP equivalent. Ask an agent of the room to do them:

1. `runs_write` `start` with `thread_id`, `agent_id` and an `input` that names the step, for example `Call ws_validate_views and report any errors.`
2. Poll `runs_read` `status` with the returned `execution_id` until it finishes, then read its reply with `rooms_read` `messages`.

Tell the user when a step was done this way. If the user prefers, they can open the room in Alive and check the view tab themselves.
