namespace ScpslVisionLogger
{
    using System.ComponentModel;
    using Exiled.API.Interfaces;

    /// <summary>
    /// Plugin configuration (DNT-479), exposed through EXILED's YAML config system
    /// at %AppData%/EXILED/Configs/&lt;port&gt;-config.yml. Implements <see cref="IConfig"/>,
    /// which requires <see cref="IsEnabled"/> and <see cref="Debug"/>.
    /// </summary>
    public sealed class Config : IConfig
    {
        [Description("Whether the logging plugin is enabled.")]
        public bool IsEnabled { get; set; } = true;

        [Description("Whether EXILED debug messages are shown for this plugin.")]
        public bool Debug { get; set; } = false;

        [Description("Milliseconds between logged ticks (default 100 = 10 ticks/s).")]
        public int TickIntervalMs { get; set; } = 100;

        [Description("Output log path the Python capture side reads. Relative paths " +
                     "resolve to the server working directory. See docs/log-protocol.md.")]
        public string LogPath { get; set; } = "EXILED/Logs/scpsl_vision.log";
    }
}
