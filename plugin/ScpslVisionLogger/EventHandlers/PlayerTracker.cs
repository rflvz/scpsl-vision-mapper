namespace ScpslVisionLogger.EventHandlers
{
    using System.Collections.Generic;
    using Exiled.API.Enums;
    using Exiled.API.Features;

    /// <summary>
    /// Tracks the room each player was last seen in and reports discrete
    /// room-change transitions (DNT-479).
    ///
    /// EXILED exposes no per-player "room changed" event, so the change is
    /// detected by polling <see cref="Player.CurrentRoom"/> once per tick and
    /// comparing it to the previous tick. This class holds only that state; the
    /// <see cref="Logging.TickLogger"/> drives the polling and the file I/O.
    /// </summary>
    public sealed class PlayerTracker
    {
        private readonly Dictionary<Player, RoomType> lastRoom = new();

        /// <summary>
        /// Records <paramref name="current"/> as the player's room and reports
        /// whether it changed since the previous tick.
        /// </summary>
        /// <param name="player">The player being sampled.</param>
        /// <param name="current">The room the player is in this tick.</param>
        /// <param name="previous">The room the player was in last tick (only meaningful when the method returns <c>true</c>).</param>
        /// <returns><c>true</c> if the player crossed into a new room since last tick.</returns>
        public bool TryGetTransition(Player player, RoomType current, out RoomType previous)
        {
            if (lastRoom.TryGetValue(player, out previous))
            {
                if (previous == current)
                    return false;

                lastRoom[player] = current;
                return true;
            }

            // First sample for this player: record it, but it is not a transition.
            lastRoom[player] = current;
            previous = current;
            return false;
        }

        /// <summary>Drops a player's tracked room (e.g. on disconnect).</summary>
        public void Forget(Player player) => lastRoom.Remove(player);

        /// <summary>Clears all tracked state (e.g. on round restart or plugin disable).</summary>
        public void Clear() => lastRoom.Clear();
    }
}
