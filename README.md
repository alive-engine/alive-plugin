# Alive

Connects your assistant to Alive at engine.alive.dev and adds the skills Alive agents use: dashboards, decks, sites, applets, spreadsheets, boards, wikis, the Estate, personas and deployments.

The plugin holds no credentials. The first time your assistant calls Alive, you sign in at engine.alive.dev and approve the connection. You can revoke it under Settings > Access tokens.

## Install

**Claude Code**

```
claude plugin marketplace add https://engine.alive.dev/api/plugin/marketplace.json
claude plugin install alive@alive
```

New skills arrive with `claude plugin marketplace update alive`, or automatically once you turn on auto-update for the marketplace in `/plugin`.

**Claude (web, desktop and Cowork)**

An organization owner uploads https://engine.alive.dev/api/plugin/alive.zip under Organization settings > Plugins & skills. Without a plugin, add a custom connector with the address https://engine.alive.dev/mcp.

**Codex and ChatGPT**

Add the zip as a plugin, or connect the server alone with `codex mcp add alive --url https://engine.alive.dev/mcp`.

**Cursor**

Unzip the plugin into `~/.cursor/plugins/local/alive`, then reload Cursor.

**Gemini CLI**

Unzip the plugin into a folder named `alive`, then run `gemini extensions install ./alive`.

## What is inside

- `alive` MCP server: https://engine.alive.dev/mcp
- `skills/`: the skills bundled with Alive, plus `alive-connector`, which maps their tool names to the MCP server
- Manifests for Claude (`.claude-plugin/`), Cursor (`.cursor-plugin/`), Codex and ChatGPT (`plugin.json`, `mcp.json`) and Gemini CLI (`gemini-extension.json`)

Guide: https://docs.alive.dev/start/plugin/
