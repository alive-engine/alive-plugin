---
name: dashboard-creator
description: "Build Dashboard tabs from a script (or static data) that outputs charts, metrics and tables. Use when the user asks for a dashboard, chart, KPI or data panel."
metadata:
  author: alive-engine
  version: "2.3"
---

> Outside Alive, read the `alive-connector` skill first. It maps the tools named here to the Alive MCP server.

# Dashboard Creator

## When to Use

- User asks for a dashboard, chart, metric, or data visualization
- User wants to display data from a database, API, file, or command output
- User asks to modify or refine an existing dashboard

## When NOT to Use

- User wants a static report or document
- User wants custom interactive UI beyond the built-in panel types → **applet-creator**
- User wants a full website → **site-builder**
- User wants an editable table of figures or formulas → **spreadsheet-creator**

## Directory Structure

A dashboard owns a single folder under `dashboards/` containing both its
definition (SKILL.md, scripts) **and** its instance JSON files. Mirroring
the wiki layout, there is no separate `dashboard-defs/` tree.

```
dashboards/
  {def-id}/                     # one folder per dashboard kind (you create this)
    SKILL.md                    # frontmatter = metadata, body = param schema + docs
    scripts/
      run.py                    # self-contained script (or run.sh, run.ts, run.js)
    {instance-id}.json          # one or more instances of this dashboard
```

### Dashboard Definition (`dashboards/{def-id}/SKILL.md`)

Each dashboard definition is a SKILL.md file:

```markdown
---
name: daily-active-users
description: "Shows daily active user counts with regional breakdown"
---

## Parameters

| Name   | Type   | Default | Description         |
| ------ | ------ | ------- | ------------------- |
| days   | number | 30      | Number of days back |
| region | string | "all"   | Region filter       |

## Notes

Connects to the analytics PostgreSQL database.
Requires DATABASE_URL in environment.
```

### Dashboard Instance (`dashboards/{def-id}/{instance-id}.json`)

An instance is one of two modes. **Always prefer script mode** — it keeps data fresh and the dashboard self-updating. Only fall back to inline mode when there is genuinely no data source to query.

**Script mode (preferred)** — the platform executes the script and renders the result:

```json
{
  "def": "daily-active-users",
  "title": "DAU - Europe (last 7 days)",
  "script": "dashboards/daily-active-users/scripts/run.py",
  "params": { "days": 7, "region": "eu" },
  "refreshInterval": 30
}
```

**Inline mode (fallback only)** — the instance embeds a `DataResult` directly (no script field). Use this when there is no real data source and the data is static:

```json
{
  "def": "daily-active-users",
  "title": "DAU – Europe (last 7 days)",
  "panels": [
    {
      "title": "Daily Active Users",
      "type": "timeseries",
      "data": {
        "labels": ["Mon", "Tue", "Wed", "Thu", "Fri"],
        "series": [{ "name": "EU", "values": [120, 135, 148, 141, 160] }]
      }
    }
  ]
}
```

- `def`: references the dashboard definition directory name
- `script` (script mode): path to the entry script, relative to the room root (do not prepend the room subdir)
- `params` (script mode, optional): filter/config values passed to the script — not data arrays
- `refreshInterval` (script mode, optional): auto-refresh interval in seconds (minimum 5); omit or set to 0 for manual-only refresh
- `panels` (inline mode): a `DataResult`-shaped payload embedded directly in the instance

## How the UI discovers and renders dashboards

You do **not** register a dashboard anywhere. The thread page automatically:

1. Walks every `dashboards/{def-id}/*.json` file (one level deep under each def folder).
2. Parses each file as a dashboard instance and creates a tab for it. Tabs appear in `modified_at` order; saving a new file makes it the active tab.
3. For **inline mode** instances (no `script` field): renders the embedded `panels` array directly.
4. For **script mode** instances: opens the tab and calls the platform's run-script endpoint, which executes `script` inside the sandbox, parses stdout as a `DataResult`, and renders `panels`. `refreshInterval` re-runs the script on a timer.

So the contract is: drop a valid JSON file in `dashboards/{def-id}/`, and a tab appears. No restart, no deploy step, no separate registration. Conversely, removing the JSON removes the tab.

Room tab **order**, landing tab, and hidden tabs are preferences in `.alive/room.json` (`tabOrder`, `landingTab`, `hiddenTabs`). That file is not a catalog: it never creates a view. Unknown tab ids are ignored. Write it only to change presentation.

Malformed JSON is silently skipped (the tab won't appear). Files at the top level of `dashboards/` (i.e. not inside a def folder) are also ignored — instances **must** live inside a def folder. If a tab is missing after you create the instance, validate the JSON and the path.

## Layout

Dashboard tabs use the full content width. Panels flow in a responsive grid: up to three columns on wide screens for inline dashboards, two for script dashboards, one on phones. Design charts and tables for a wide tab.

Users reorder panels by dragging them, including below a column, or with arrow keys.

Both dashboard modes store presentation order in `panelOrder` on the instance file. A regular layout uses an array of panel ids (titles when `id` is omitted). An uneven layout uses an object such as `{"columns":[["summary","history"],["backlog"]]}`, with one array per column. At other widths the dashboard reads across the saved rows and redistributes the cards. Missing keys are ignored and unlisted panels are appended in source order. Omit `panelOrder` to use the source order.

When you rewrite an instance JSON, preserve an existing `panelOrder`.

Give a panel an `id` when its title may change, or when two panels share a title. Without `id`, identity is the title. Duplicate titles are not stable across refreshes.

## Script Convention

The entry script must be named `run.*` and placed in `scripts/`:

| Extension | Runner  |
| --------- | ------- |
| `.sh`     | bash    |
| `.py`     | python3 |
| `.ts`     | bun run |
| `.js`     | node    |

### Input

Parameters are passed via the `DATA_SOURCE_ARGS` environment variable as a JSON string:

```python
import os, json
args = json.loads(os.environ.get("DATA_SOURCE_ARGS", "{}"))
days = args.get("days", 30)
```

`params` is for filter/config values only (e.g. `{"days": 7, "region": "eu"}`).

### Working directory (critical)

The platform runs the script inside a sandbox where:

- **`/room`** is the chat room root — the same root you see when you `ws_bash` (`pwd` prints `/room`).
- **`cwd`** is the script's own `scripts/` directory (e.g. `/room/dashboards/{def-id}/scripts`).
- **`__file__`** resolves to the absolute path of `run.py` inside the sandbox.

Relative paths like `Path("data/foo.json")` or `open("wikis/...")` resolve under `.../scripts/`, not under the room root. **Always** resolve file paths from the room root explicitly:

```python
from pathlib import Path
ROOM_ROOT = Path(__file__).resolve().parents[3]   # scripts → def folder → dashboards → /room
digest = (ROOM_ROOT / "digests" / "today.md").read_text()
```

Three levels up gets you to `/room`. Sibling directories (`digests/`, `wikis/`, `applets/`, etc.) are reachable from there. Filesystem access is constrained by the project's `.alive/permissions.json` `_default` entry, the same allow-list that gates `ws_bash`.

### Test the script the way the platform runs it

Local ad-hoc runs from the repo root use a different `cwd` and will mask path bugs. Mirror the platform exactly by `cd`-ing to the script's directory before running it:

```bash
(cd dashboards/{def-id}/scripts && python3 run.py)
```

If that prints valid JSON matching `DataResult`, the script will work in the platform. If it raises `IndexError` on `parents[N]` or `FileNotFoundError` on a sibling, fix the path arithmetic before declaring it done.

### Scripts fetch, they don't embed

Hardcoding a sequence of values inside a script defeats the purpose — the script exists so that data is fetched or computed fresh on every run, keeping the model context free of raw data blobs. If no real data source exists yet, use inline mode instead.

### Output

The script must print valid JSON to **stdout** matching the `DataResult` schema below. All other output (logs, progress) must go to **stderr**.

**Errors and empty data:** The UI only reads the `panels` array from stdout. If the script prints JSON without a `panels` key (e.g. `{"error": "..."}`), or an empty `panels` array, the user sees a generic “no panels” message. On failure, still emit a `DataResult` with at least one panel (e.g. a `table` with a single row describing the error, or a `metric` with a clarifying `changeLabel`) and put diagnostics on **stderr**.

## DataResult Schema

```typescript
interface DataResult {
  title: string;
  description?: string;
  panels: DataPanel[];
}

interface DataPanel {
  id?: string; // stable layout identity; falls back to title
  title: string;
  type: "timeseries" | "bar" | "pie" | "table" | "metric";
  data: TimeseriesData | BarData | PieData | TableData | MetricData;
}

interface TimeseriesData {
  labels: string[]; // x-axis labels
  series: { name: string; values: number[] }[];
  unit?: string;
}

interface BarData {
  categories: string[];
  series: { name: string; values: number[] }[];
  unit?: string;
}

interface PieData {
  labels: string[];
  values: number[];
}

interface TableData {
  columns: { key: string; label: string }[];
  rows: Record<string, unknown>[];
}

interface MetricData {
  value: number;
  unit?: string;
  change?: number; // percentage change
  changeLabel?: string; // e.g. "vs last month"
}
```

### Unit Rules

The `unit` field is ONLY for short measurement or currency symbols: `"°C"`, `"%"`, `"ms"`, `"MB"`, `"$"`, `"kg"`.

Do NOT set `unit` for countable nouns like `"users"`, `"actions"`, `"requests"`, `"items"`, `"news"`. The unit is glued to every value and axis tick (`1204users`). If what you're counting is already clear from the panel title or series name, omit `unit` entirely.

## Workflow

1. Create the `dashboards/` parent if it doesn't exist
2. Explore the environment to understand what data is available (databases, APIs, files, commands)
3. Create the dashboard definition directory: `dashboards/{def-id}/`
4. Write the `SKILL.md` with parameter schema in that directory
5. Write a self-contained `scripts/run.*` script that fetches or computes all values at runtime; skip to step 8 if inline mode.
6. Test the script the way the platform runs it: `(cd dashboards/{def-id}/scripts && python3 run.py)`, optionally with a mocked `DATA_SOURCE_ARGS=...` prefix; validate the JSON output matches `DataResult`
7. Fix any errors until the output is valid JSON
8. Create a dashboard instance at `dashboards/{def-id}/{instance-id}.json` with the `script` path and default params; add `refreshInterval` if the data changes over time. If the file already exists, preserve its `panelOrder`
9. Call `ws_validate_views` to confirm the UI discovers the instance
