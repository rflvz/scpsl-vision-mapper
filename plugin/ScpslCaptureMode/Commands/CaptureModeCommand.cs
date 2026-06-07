namespace ScpslCaptureMode.Commands
{
    using System;
    using System.Linq;
    using CommandSystem;
    using Exiled.API.Features;
    using LightContainmentZoneDecontamination;
    using PlayerRoles;
    using RemoteAdmin;

    /// <summary>
    /// <c>capturemode</c> — one command to set up a solo ground-truth capture session.
    ///
    /// Single-player SCP:SL rounds end almost instantly (RoundSummary detects a single
    /// surviving team and closes the round). This command makes sustained LCZ walking
    /// possible by:
    ///   1. starting the round if it has not started yet,
    ///   2. locking the round so RoundSummary never ends it (Round.IsLocked),
    ///   3. spawning the operator as Class-D, who spawns in the LCZ detention block —
    ///      guaranteeing a Light Containment Zone start,
    ///   4. disabling LCZ decontamination so LCZ never turns lethal mid-capture
    ///      (DecontaminationController.DecontaminationOverride = Disabled).
    ///
    /// Registered on the client console, Remote Admin, and the server (game) console so it
    /// works wherever the operator types it. When run from the server console (no player
    /// sender), it targets the only connected verified player.
    /// </summary>
    [CommandHandler(typeof(ClientCommandHandler))]
    [CommandHandler(typeof(RemoteAdminCommandHandler))]
    [CommandHandler(typeof(GameConsoleCommandHandler))]
    public sealed class CaptureModeCommand : ICommand
    {
        public string Command { get; } = "capturemode";

        public string[] Aliases { get; } = { "capmode", "cap" };

        public string Description { get; } =
            "Locks the round and spawns you as Class-D in LCZ for ground-truth capture (DNT-480).";

        public bool Execute(ArraySegment<string> arguments, ICommandSender sender, out string response)
        {
            // From RA / client console the sender maps to a player; from the server
            // console it does not, so fall back to the lone connected player.
            Player player = Player.Get(sender as CommandSender);
            if (player is null || player.IsHost)
                player = Player.List.FirstOrDefault(p => p.IsVerified && !p.IsHost && !p.IsNPC);

            if (player is null)
            {
                response = "Capture mode: no verified player connected. Join the server first, then run this.";
                return false;
            }

            if (!Round.IsStarted)
                Round.Start();

            Round.IsLocked = true;

            // Stop LCZ from decontaminating (~15 min in) so it stays walkable indefinitely.
            if (DecontaminationController.Singleton != null)
                DecontaminationController.Singleton.DecontaminationOverride =
                    DecontaminationController.DecontaminationStatus.Disabled;

            player.Role.Set(RoleTypeId.ClassD);

            response = $"Capture mode ON - round locked, LCZ decontamination disabled, " +
                       $"'{player.Nickname}' spawned as Class-D (LCZ). " +
                       "Walk the corridors to generate ground-truth frames.";
            return true;
        }
    }
}
