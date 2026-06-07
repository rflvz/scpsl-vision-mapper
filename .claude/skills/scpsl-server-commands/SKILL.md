---
name: scpsl-server-commands
description: "Trigger: SCP:SL server console, dedicated server command, server admin, forcestart, reload plugin, qué hacer en el servidor. Guide the user through SCP:SL dedicated server console commands."
license: Apache-2.0
metadata:
  author: gentleman-programming
  version: "1.0"
---

# SCP:SL Server Commands Guide

## Activation Contract

Use when the user asks what to type in the **SCP:SL dedicated server console** (EXILED + LabAPI),
how to control a round, reload the `ScpslVisionLogger` plugin, inspect server state, or
"what do I do now" while a server is running for ground-truth capture (DNT-478..482).

## Hard Rules

- Give the **canonical command**, its **aliases** in parentheses, and one line on what it does.
- For destructive actions (`quit`/`stop`, `roundrestart`, `redirect`, `restartnextround`), warn
  before recommending and confirm intent.
- Console commands take **no `/` prefix** (that prefix is for in-game RA / client console).
- If the user needs a command not in the table below, read `references/command-catalog.md` for the
  full list before answering. Never invent commands or aliases.

## Decision Gates — user goal → command

| User wants to… | Command (aliases) |
|---|---|
| Start the round now (begin capture) | `forcestart` (`fs`, `rs`, `start`, `roundstart`) |
| Restart the current round | `roundrestart` (`rr`, `restart`) |
| Restart server after this round | `restartnextround` (`rnr`) |
| Stop server after next round | `stopnextround` (`snr`) |
| Reload plugin / configs / all | `reload` (`rld`) — e.g. `reload plugins` |
| Enable/disable/list a plugin | `pluginmanager` (`plm`) |
| See connected players | `players` (`pl`, `list`) |
| Reload only configs | `config` (`cfg`) |
| Show build / version | `buildinfo` (`v`, `ver`, `version`) |
| Show server config | `srvcfg` |
| Current TPS / round seed | `tps` / `seed` |
| List room IDs (for logger sanity) | `ridlist` (`rids`) |
| EXILED custom items / roles | `customitems` (`ci`) / `customroles` (`cr`) |
| LabAPI subcommands | `labapi` (`lab`) |
| Help on any command | `help <command>` |
| Shut the server down | `quit` (`exit`, `stop`) — destructive, confirm first |

## Execution Steps

1. Identify the user's goal; map it through the Decision Gates table.
2. Reply with the canonical command + aliases + one-line effect.
3. For project capture flow, the common loop is: confirm `players` → `forcestart` → capture →
   `roundrestart` to repeat; `reload plugins` after rebuilding `ScpslVisionLogger.dll`.
4. For anything outside the table, consult `references/command-catalog.md`.

## Output Contract

Return the command, its aliases, what it does, and (if destructive) a one-line warning.

## References

- `references/command-catalog.md` — full SCP:SL console command catalog with aliases.
- `../../../docs/server-setup.md` — project server setup (DNT-478).
- `../../../docs/log-protocol.md` — log line contract the plugin emits.
