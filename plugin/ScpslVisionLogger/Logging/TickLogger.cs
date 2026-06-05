namespace ScpslVisionLogger.Logging
{
    /// <summary>
    /// Writes one log line every tick (DNT-479) in the agreed format:
    ///
    ///     timestamp | RoomType | pos_x | pos_y | pos_z | rotation_y
    ///
    /// This format is the contract with the Python capture side. Any change here
    /// MUST be mirrored in docs/log-protocol.md and scpsl_vision.capture.log_reader.
    /// </summary>
    public sealed class TickLogger
    {
        // TODO(DNT-479): sample local player RoomType + transform each tick and
        // append a formatted line to Config.LogPath.
    }
}
