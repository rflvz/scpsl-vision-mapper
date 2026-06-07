# SCP:SL Dedicated Server — Full Console Command Catalog

Source: `help` output of the dedicated server console (EXILED + LabAPI build, 2026-06-06).
Commands take **no `/` prefix** in the server console. Aliases in parentheses.

## Round & server lifecycle

| Command (aliases) | Description |
|---|---|
| `forcestart` (`fs`, `rs`, `start`, `roundstart`) | Forces the round to start. |
| `roundrestart` (`rr`, `restart`) | Restarts the round. |
| `nextround` (`nr`) | Manages server behavior when the current round ends. |
| `restartnextround` (`rnr`) | Restarts the server after the current round finishes. |
| `stopnextround` (`snr`) | Stops the server after the next round. |
| `softrestart` (`srestart`, `sr`) | Restarts the server; tells players to reconnect. |
| `redirect` (`rstop`, `rexit`, `rquit`) | Shuts down and redirects all players to a server on another port. |
| `quit` (`exit`, `stop`) | Quit the game (shut down the server). **Destructive.** |
| `idle` (`i`) | Controls server idle mode. |

## Reload & plugin/config management

| Command (aliases) | Description |
|---|---|
| `reload` (`rld`) | Reload plugins, configs, gameplay configs, RA configs, translations, permissions, or all. |
| `config` (`cfg`) | Config debugging and reloading. |
| `econfig` (`ecfg`) | Changes from one config distribution to another. |
| `pluginmanager` (`plymanager`, `plmanager`, `pmanager`, `plym`) | Enable, disable, and show plugins. |
| `permissions` (`ep`) | Handles commands about permissions. |
| `reloadtranslations` | Reloads game translations. |
| `refreshcommands` | Reloads all commands. |

## EXILED / LabAPI

| Command (aliases) | Description |
|---|---|
| `customitems` (`ci`, `cis`) | Parent command for EXILED custom items. |
| `customroles` (`cr`, `crs`) | Parent command for EXILED custom roles. |
| `labapi` (`lab`) | Parent command for all LabAPI subcommands. |

## Info & diagnostics

| Command (aliases) | Description |
|---|---|
| `players` (`pl`, `list`) | List all players. |
| `help` | All commands, or help for a specified command. |
| `buildinfo` (`v`, `ver`, `version`) | Current build info. |
| `srvcfg` | Displays the server config. |
| `seed` | Seed for the current round. |
| `tps` | Current TPS of the server. |
| `uptime` (`rounds`) | Uptime of the game. |
| `perm` | Lists your permissions. |
| `id` (`myid`) | Your current player ID. |
| `ip` (`whatismyip`, `myip`) | IP used when connecting to central servers. |
| `ridlist` (`rids`) | List all room IDs. |
| `itemlist` | List of items. |
| `rolelist` | List of roles. |
| `args` | Prints all startup args. |
| `httpinfo` (`httpconfig`, `httpconfiguration`) | Info about HTTP handling. |
| `buffer` (`bs`) | TcpConsole buffer sizes. |
| `query` | Manages query client connections. |
| `subscribe` (`sub`) / `unsubscribe` (`unsub`) | Subscribe/unsubscribe to a data feed. |
| `hello` | Hi! |

## Debug / advanced (rarely needed for capture)

| Command (aliases) | Description |
|---|---|
| `stripdown` | Print properties/fields of any instantiated object. |
| `line` (`debugline`, `drawline`, `drawableline`, `lines`) | Controls/displays the Wave system. |
| `pocketdimension` (`pocketdim`, `shadowrealm`, `pd`) | Banishes yourself to the pocket dimension. |
| `disconnect` (`dc`) | Disconnect from server. |
| `accuracystats` (`accstats`, `inaccstats`, ...) | Crosshair showing current inaccuracy. |
| `animcullingstats` (`animcullingdebug`, `animdebug`) | Animation culling stats. |
| `pauseculling` (`cullingpause`) | Toggle the culling system's pause. |
| `audiopooldebug` (`audiopoolingdebug`) | Debug info about the Audio Pooling system. |
