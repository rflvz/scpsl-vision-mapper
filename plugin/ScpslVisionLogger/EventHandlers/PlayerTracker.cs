namespace ScpslVisionLogger.EventHandlers
{
    /// <summary>
    /// Tracks the local player and emits discrete room-change events (DNT-479),
    /// so the Python side can detect transitions precisely instead of inferring
    /// them only from per-tick samples.
    /// </summary>
    public sealed class PlayerTracker
    {
        // TODO(DNT-479): subscribe to EXILED player/room events and forward
        // room-change markers to the TickLogger.
    }
}
