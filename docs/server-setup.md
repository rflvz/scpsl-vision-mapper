# Local SCP:SL server + EXILED setup (DNT-478)

Reproducible record of the local runtime the EXILED logging plugin (DNT-479) loads into, and
the **assembly references** the plugin compiles against. This setup was performed on the
project owner's Windows machine; paths below are the concrete ones in use.

Verified against: **EXILED 9.14.2** (ExMod-Team fork), dedicated-server Steam **App ID 996560**,
game version **14.2.7**, net48.

Install root (everything server-side lives here): `C:\Users\macac\scpsl-server\`

---

## 0. Prerequisites

- Windows 10/11.
- ~5 GB free disk.
- A Steam/Northwood **game client** (App ID 700330) to actually walk LCZ — the dedicated server
  is headless; you join it from the normal game client. **This is the only step the agent cannot
  do for you.**
- .NET SDK present (`dotnet` builds the plugin).

---

## 1. SteamCMD

Downloaded and extracted to `C:\Users\macac\scpsl-server\steamcmd\steamcmd.exe`
(from <https://steamcdn-a.akamaihd.net/client/installer/steamcmd.zip>).

## 2. Dedicated server (App ID 996560, anonymous)

```powershell
C:\Users\macac\scpsl-server\steamcmd\steamcmd.exe `
  +force_install_dir C:\Users\macac\scpsl-server\server `
  +login anonymous +app_update 996560 validate +quit
```

> **Gotcha — run it TWICE on a fresh machine.** The first invocation self-updates SteamCMD and
> the `app_update` aborts with `ERROR! Failed to install app '996560' (Missing configuration)`,
> leaving only a `steamapps` folder. Re-run the *exact same command*; the second run completes
> (`Success! App '996560' fully installed`, ~736 MB).

Resulting paths:

| Thing | Path |
|---|---|
| `<SERVER_DIR>` | `C:\Users\macac\scpsl-server\server` |
| `LocalAdmin.exe` (console wrapper) | `<SERVER_DIR>\LocalAdmin.exe` |
| Managed assemblies (`Assembly-CSharp-firstpass.dll` = MEC, `UnityEngine.CoreModule.dll`, …) | `<SERVER_DIR>\SCPSL_Data\Managed\` |
| Per-port server config | `%AppData%\SCP Secret Laboratory\config\7777\` |

## 3. Install EXILED 9.14.2

The installer is **interactive** by default (prompts for a version and reads a keypress) — it
throws `Cannot read keys ... console input has been redirected` when run non-interactively.
Use the flags to skip the prompt:

```powershell
# Exiled.Installer-Win.exe downloaded from the ExMod-Team release assets.
.\Exiled.Installer-Win.exe `
  --path C:\Users\macac\scpsl-server\server `
  --target-version 9.14.2 --skip-version-select --exit
```

> **EXILED 9.14 is loaded through LabAPI**, so its assemblies are split across TWO locations
> (this differs from older EXILED, which kept everything under `%AppData%\EXILED`):

| Component | Path |
|---|---|
| `Exiled.API.dll` (Player, Room, RoomType, Log, `Plugin<TConfig>`, `IConfig`) | `%AppData%\SCP Secret Laboratory\LabAPI\dependencies\global\` |
| `Exiled.Events.dll`, bundled EXILED plugins, dependencies | `%AppData%\EXILED\Plugins\` |
| `Exiled.Loader.dll` (LabAPI loader entry) | `%AppData%\SCP Secret Laboratory\LabAPI\plugins\global\` |
| **Our plugin drops here** | `%AppData%\EXILED\Plugins\ScpslVisionLogger.dll` |
| Per-plugin configs (auto-generated on first enable) | `%AppData%\EXILED\Configs\` |

These two EXILED locations are one half of the plugin's build references; `Managed\` is the
other half. They map to the `.csproj` properties `LabApiGlobal`, `ExiledPlugins`, and
`ScpslManaged` respectively (overridable via env vars `LABAPI_GLOBAL` / `EXILED_PLUGINS` /
`SCPSL_MANAGED`).

## 4. Build the plugin (DNT-479)

```powershell
cd C:\Users\macac\mlscp\plugin\ScpslVisionLogger
dotnet build -c Release `
  -p:ScpslManaged="C:\Users\macac\scpsl-server\server\SCPSL_Data\Managed"
# (LabApiGlobal / ExiledPlugins default to the %AppData% paths above.)
```

Output: `bin\Release\ScpslVisionLogger.dll`. Copy it to `%AppData%\EXILED\Plugins\`.

## 5. Launch + acceptance (DNT-478 / DNT-479 done)

```powershell
cd C:\Users\macac\scpsl-server\server
.\LocalAdmin.exe 7777
```

Confirmed in the console output:

```
[Exiled.Loader] Loading EXILED Version: 9.14.2
[Exiled.Loader] Loaded plugin ScpslVisionLogger@1.0.0
[ScpslVisionLogger] ScpslVisionLogger enabled - logging every 100 ms to EXILED/Logs/scpsl_vision.log
[Exiled.API] ScpslVisionLogger v0.1.0 by Rafa has been enabled!
...
Waiting for players...
```

The ground-truth log is created on enable at (relative to the server cwd):

```
C:\Users\macac\scpsl-server\server\EXILED\Logs\scpsl_vision.log
```

It stays **empty (0 bytes)** until a *verified, non-host, non-NPC* player occupies a room — the
tick loop has nothing to write with only the headless host present. That is correct behavior.

**Remaining manual step (only the human can do this):** launch the game client, open the console
(`` ` ``), `connect 127.0.0.1:7777`, and walk LCZ through the 7 target room types
(straight, curve, T-junction, crossing, SCP-914, checkpoint A, checkpoint B). Tick lines then
appear in `scpsl_vision.log` and the Python capture side (`scpsl_vision.capture.log_reader`)
consumes them.

---

## Notes / gotchas

- **No public listing needed.** Local capture only needs a loopback client connection; "won't be
  visible on the public server list" in the banner is expected and fine for direct connect.
- **Locale.** The machine is es-ES (comma decimals). The plugin formats every float with
  `CultureInfo.InvariantCulture` so the log always uses `.` decimals — required for Python
  `float()` on the capture side. Do not remove the invariant-culture formatting.
- **EXILED has no `OnUpdate` and no per-player "room changed" event.** The plugin runs its tick
  loop with an MEC coroutine (`Timing.RunCoroutine` + `Timing.WaitForSeconds`) and detects room
  changes by **polling** `Player.CurrentRoom` each tick. Intentional and version-robust.
- **Reference, do not commit, the assemblies.** The `.dll`s are machine-local; the `.csproj`
  points at them by property/env-var path. `data/`, `models/` stay gitignored.
