namespace ScpslVisionLogger
{
    using System;
    using Exiled.API.Features;
    using ScpslVisionLogger.EventHandlers;
    using ScpslVisionLogger.Logging;

    /// <summary>
    /// EXILED plugin entrypoint (DNT-479).
    ///
    /// On enable it opens the ground-truth log and starts a per-tick MEC
    /// coroutine that records, for every verified player, the raw EXILED
    /// RoomType plus position/yaw — the auto-labeled stream the Python capture
    /// side consumes. See docs/log-protocol.md for the wire format.
    /// </summary>
    public sealed class Plugin : Plugin<Config>
    {
        public override string Name => "ScpslVisionLogger";

        public override string Author => "Rafa";

        public override Version Version { get; } = new(0, 1, 0);

        private PlayerTracker tracker;
        private TickLogger logger;

        public override void OnEnabled()
        {
            tracker = new PlayerTracker();
            logger = new TickLogger(Config, tracker);
            logger.Start();

            Log.Info($"{Name} enabled — logging every {Config.TickIntervalMs} ms to {Config.LogPath}");

            base.OnEnabled();
        }

        public override void OnDisabled()
        {
            logger?.Stop();
            logger = null;
            tracker = null;

            base.OnDisabled();
        }
    }
}
