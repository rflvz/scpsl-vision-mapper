namespace ScpslCaptureMode
{
    using System;
    using Exiled.API.Features;

    /// <summary>
    /// EXILED plugin entrypoint for the ground-truth capture rig.
    ///
    /// This plugin is DELIBERATELY separate from ScpslVisionLogger. The logger has a
    /// single responsibility — record ground-truth RoomType per tick. Controlling the
    /// capture *session* (starting/locking the round, spawning the operator as Class-D
    /// so they begin in Light Containment Zone) is a different concern and lives here.
    ///
    /// All behaviour is exposed through the <c>capturemode</c> command; EXILED registers
    /// the command automatically by scanning this assembly for [CommandHandler]. There is
    /// nothing to wire in OnEnabled/OnDisabled.
    /// </summary>
    public sealed class Plugin : Plugin<Config>
    {
        public override string Name => "ScpslCaptureMode";

        public override string Author => "Rafa";

        public override Version Version { get; } = new(0, 1, 0);
    }
}
