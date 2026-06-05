using System;

namespace ScpslVisionLogger
{
    /// <summary>
    /// EXILED plugin entrypoint (DNT-479).
    ///
    /// Registers event handlers and the per-tick logger that writes the
    /// ground-truth RoomType stream consumed by the Python capture side.
    /// See docs/log-protocol.md — the single source of truth for the format.
    ///
    /// NOTE: This is a scaffold. The actual EXILED base class
    /// (Exiled.API.Features.Plugin&lt;Config&gt;) and lifecycle overrides
    /// (OnEnabled / OnDisabled) are wired in DNT-479 once the EXILED SDK is
    /// referenced (DNT-478).
    /// </summary>
    public sealed class Plugin
    {
        public string Name => "ScpslVisionLogger";
        public string Author => "Rafa";
        public Version Version => new Version(0, 1, 0);

        // TODO(DNT-479): inherit Exiled.API.Features.Plugin<Config>,
        // subscribe EventHandlers.PlayerTracker in OnEnabled, start TickLogger.
    }
}
