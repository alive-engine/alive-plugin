# Troubleshooting

Check live state with tools before answering (`list_deployments`,
`thread_summary`, the room files). Then walk the matching list.

## A deployment did not run

- Is the deployment active (not paused or completed)? Has it reached its
  `max_executions`?
- Is the room active? Paused or archived rooms freeze all automation.
- Does the trigger match exactly?
  - Sigil: the message used `!name` with the same bare name the trigger
    listens to, in the same room. Sigils inside code blocks are ignored.
  - File event: the path filter matches (`docs/*` is a prefix match).
  - Kanban event: board, card and status filters match.
  - After deployment: the parent run completed and the chain is not
    circular.
  - Counter: the threshold is reached; the count resets after each fire.
- Schedule: is the next run in the future? A one-time start in the past
  never runs.
- Does the acting user have model access and the connector authorizations
  this job needs? Did someone else's edit change the acting user?

## It ran too often

- Use narrower sigil names (`invoice-received`, not `received`).
- Add file path or kanban filters.
- Use a counter to batch instead of one run per event.
- Tell agents not to write trigger sigils in replies unless intended: an
  agent reply can start another run.
- Pause the deployment while you fix it.

## The output landed in the wrong place

Placement follows the trigger. Runs started by a message (a prompt, an
event, a finished deployment) reply on that branch. Manual and scheduled
runs post a new top-level message. To thread output under earlier work,
chain it with an `after_deployment` or event trigger.

## The agent missed context

A fresh run (manual or scheduled) sees no room history by design; it relies
on its instructions, the room files and its tools. Chain it off a message
to see that branch, put the needed context in files, and check the files
exist and the agent may read them.

## Someone cannot see or edit something

| Symptom | Fix |
| --- | --- |
| Cannot see the workspace | Grant workspace access (at least Read). |
| Sees the workspace but not the room | Rooms have their own access: grant room access. |
| Cannot edit a file | Grant Write on the room or workspace. |
| Their deployment cannot use a connector | The acting user must authorize the connector. |
| Cannot find an Estate item | Estate items follow the access of their room; without room access the item stays hidden. |

## A view tab does not appear

The files do not match that view's on-disk layout. Run
`ws_validate_views` (covers applets, dashboards, sites, kanbans and wikis;
for decks, briefs and spreadsheets, check the folder layout directly), then
fix the layout using the view's creator skill.

## A run failed

Open its trace: the failing step, tool error or model error is there. Fix
the instructions, files or authorization, then run it again by hand before
relying on the trigger.
