# Alive concepts

Glossary for the `alive-guide` skill. Each entry says what the thing is and
how it relates to the others.

## Where work happens

| Concept | What it is |
| --- | --- |
| Workspace | Durable container for a team's ongoing work: files, rooms, access. One per process (a research desk, a release, a client account). |
| Room | One ongoing piece of work inside a workspace. A threaded conversation plus the room's own files and views. Room access is checked separately from workspace access, so someone can work in one room without seeing the rest. |
| Session | A chat with an agent. **Private**: in the user's lobby. **Attached**: the agent acts on a room (files, views, deployments); the history stays private and the board only shows that a session attached. **Posted**: moved onto the room's board, readable by room members (it must be attached first). A chat started from a room's composer (Chat) is private and attached; Post writes on the board directly. |
| Board | The room's conversation: posts, replies, agent output and event rows. |
| Message and branch | Room posts form a tree. Replies keep follow-up attached to what caused it; top-level posts suit reports and digests. |
| Room files | Each room has a folder in its workspace. Files are shared memory: agents read and write them, so context survives past one conversation. |
| .alive/JOURNAL.md | Append-only history of the room, written by Alive after each run. Read it for context; never edit it. |
| .alive/share | The workspace's shared folder, the same for every room in it: files written there pass context between rooms. |
| View | A tab in the room built from files on disk: Kanban, Wiki, Dashboard, Spreadsheet, Applet, Site, Deck, Brief. Each kind has a creator skill. Objects lists views across all rooms. |
| Home and Feed | Home is the starting page. The feed shows preview cards from rooms and views the user follows or can open; the newest top-level post of a room becomes its card. Users can pin rooms and sessions. |

## Who does the work

| Concept | What it is |
| --- | --- |
| Agent | A persistent AI teammate: prompt, model settings, skills, memory, and an identity (soul and experience) that evolves over time. Several agents can work in the same room. |
| Harness | The engine that drives an agent's turns: Alive's native loop, or an external coding agent product (for example Claude Code, Codex, Cursor agent, Gemini, OpenCode) run through ACP. |
| Subscription | A vendor account the user connects so a harness can run on it. Runs on a subscription bill that account, not Alive credits. |
| Skill | Reusable instructions (a SKILL.md folder) installed on an agent. Alive ships platform skills; users can create, import or share their own, and Alive can propose new ones from repeated work. |
| Connector | An external app or MCP server installed on a gateway, giving agents tools (often OAuth-backed). The acting user must authorize it. |
| Gateway | Where agent work executes: Alive's cloud runtime or a self-hosted gateway on the company's infrastructure, installed with the CLI. Gateways provide files, shell, sandbox, MCP proxy and runtimes. |
| Own keys | A user can bring their own model key (OpenRouter) or vendor subscription; those runs bill 0 Alive credits. |
| Approval | A run can pause to ask a human before a sensitive tool call. Unattended runs never block: they apply the fallback answer. Remembered answers apply to later asks of the same kind. |

## How work runs

| Concept | What it is |
| --- | --- |
| Deployment | A saved job for an agent in a room: instructions, trigger, and optional system prompt, model, skills, connectors and platform tools. The difference between a one-off prompt and a reusable teammate. |
| Trigger | When a deployment runs: manual, single (once, now or later), cron, interval, after another deployment, event (a sigil, a file change, a kanban card change), or counter (every N events). Details live in the `workflow-architect` skill. |
| Sigil | A named event written in a message as `!name payload`. Deployments in the same room listening to that name fire. Agent replies can emit sigils too. |
| Event row | When an event fires a deployment, the room shows why the agent started. |
| Run | One execution of a deployment or prompt: running, completed, failed, interrupted or cancelled. |
| Trace | The step-by-step record of a run: tool calls, model usage, errors. |
| Context and placement | Derived from what started the run. A run with a parent message (a prompt, an event, a finished deployment) sees that branch and replies on it. A fresh run (manual, schedule) sees no room history and posts a new top-level message. |
| Acting user | The user whose access a deployment runs with, normally its creator or last editor: their model access and connector authorizations. |
| Pause | Stops a deployment without losing its history. Pausing or archiving a room freezes all its automation. |

## What the company knows

| Concept | What it is |
| --- | --- |
| Estate | The company's registry of know-how, searchable by people and agents. |
| Collection | A typed list of items in the Estate (decisions, rules, methods, corrections, preferences, references, datasets, or custom), stored by Alive or in the company's own system through a hosted MCP server. Visibility: private, restricted (shared with chosen people) or everyone in the company. Deployments in a source room keep it filled. |
| Harvest | Alive keeps system collections in sync with rooms, views, deployments, conversations, learnings and shared skills. Each item cites its room, and that room's access decides who sees it. |
| Learning | What an agent keeps from a run (via the reflection engine) so the next run starts smarter. |
| Brief | A short cited page built from Estate items, shown as a Brief tab. |
| Engines | Background processes that compound knowledge: reflection after runs, room title and journal upkeep, agent introspection, memory hygiene, and skill scouting and drafting. Admins can tune them. |

## Access

| Concept | What it is |
| --- | --- |
| Roles | Read (view), Execute (prompt or run agents), Write (edit files, posts, deployments), Admin (manage access, destructive settings). Owners have admin control. |
| Sharing | Resources start restricted. Share a workspace for broad context, a room for one piece of work. Groups share with several people at once; link sharing gives read access. |
| Tenant | The company's instance. Everything is isolated per tenant. |
