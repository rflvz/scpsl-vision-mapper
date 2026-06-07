namespace ScpslCaptureMode
{
    using System.ComponentModel;
    using Exiled.API.Interfaces;

    /// <summary>
    /// Capture-mode plugin configuration, exposed through EXILED's YAML config system.
    /// Implements <see cref="IConfig"/>, which requires <see cref="IsEnabled"/> and
    /// <see cref="Debug"/>.
    /// </summary>
    public sealed class Config : IConfig
    {
        [Description("Whether the capture-mode command is enabled.")]
        public bool IsEnabled { get; set; } = true;

        [Description("Whether EXILED debug messages are shown for this plugin.")]
        public bool Debug { get; set; } = false;
    }
}
