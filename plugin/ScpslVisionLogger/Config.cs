using System.ComponentModel;

namespace ScpslVisionLogger
{
    /// <summary>
    /// Plugin configuration (DNT-479). Exposed through EXILED's config system.
    /// </summary>
    public sealed class Config
    {
        [Description("Whether the logging plugin is enabled.")]
        public bool IsEnabled { get; set; } = true;

        [Description("Milliseconds between logged ticks.")]
        public int TickIntervalMs { get; set; } = 100;

        [Description("Absolute path to the output log file the Python capture side reads.")]
        public string LogPath { get; set; } = "data/raw/server.log";
    }
}
