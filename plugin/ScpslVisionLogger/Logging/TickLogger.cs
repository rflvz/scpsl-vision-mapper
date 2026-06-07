namespace ScpslVisionLogger.Logging
{
    using System;
    using System.Collections.Generic;
    using System.Globalization;
    using System.IO;
    using System.Text;
    using Exiled.API.Enums;
    using Exiled.API.Features;
    using MEC;
    using ScpslVisionLogger.EventHandlers;
    using UnityEngine;

    /// <summary>
    /// Writes the ground-truth log every tick (DNT-479) in the contract format
    /// documented in docs/log-protocol.md — the single source of truth shared
    /// with scpsl_vision.capture.log_reader:
    ///
    ///     tick:    timestamp|RoomType|pos_x|pos_y|pos_z|rotation_y
    ///     change:  timestamp|ROOM_CHANGE|old_room|new_room|pos_x|pos_y|pos_z|rotation_y
    ///
    /// The plugin logs the RAW EXILED RoomType for every room; scope filtering
    /// (LCZ-only) happens on the Python side. The tick loop is an MEC coroutine
    /// because EXILED has no OnUpdate event.
    /// </summary>
    public sealed class TickLogger
    {
        private readonly Config config;
        private readonly PlayerTracker tracker;
        private StreamWriter writer;
        private CoroutineHandle loop;

        public TickLogger(Config config, PlayerTracker tracker)
        {
            this.config = config;
            this.tracker = tracker;
        }

        /// <summary>Opens the log file and starts the per-tick coroutine.</summary>
        public void Start()
        {
            string path = Path.GetFullPath(config.LogPath);
            Directory.CreateDirectory(Path.GetDirectoryName(path));

            // Contract: UTF-8 without BOM, LF line endings, append mode.
            writer = new StreamWriter(path, append: true, new UTF8Encoding(encoderShouldEmitUTF8Identifier: false))
            {
                AutoFlush = true,
                NewLine = "\n",
            };

            loop = Timing.RunCoroutine(TickLoop());
        }

        /// <summary>Stops the coroutine and flushes/closes the log file.</summary>
        public void Stop()
        {
            Timing.KillCoroutines(loop);
            tracker.Clear();
            writer?.Flush();
            writer?.Dispose();
            writer = null;
        }

        private IEnumerator<float> TickLoop()
        {
            float interval = Math.Max(1, config.TickIntervalMs) / 1000f;

            while (true)
            {
                long timestamp = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();

                foreach (Player player in Player.List)
                {
                    if (player is null || !player.IsVerified || player.IsHost || player.IsNPC)
                        continue;

                    Room room = player.CurrentRoom;
                    if (room is null)
                        continue; // No ground-truth room this tick (elevator, pocket, etc.).

                    RoomType current = room.Type;
                    Vector3 position = player.Position;
                    // Player.Rotation is a Quaternion; yaw is its Y euler component.
                    float yaw = player.Rotation.eulerAngles.y;

                    // Emit the room-change marker BEFORE the tick line at the same timestamp.
                    if (tracker.TryGetTransition(player, current, out RoomType previous))
                        WriteRoomChange(timestamp, previous, current, position, yaw);

                    WriteTick(timestamp, current, position, yaw);
                }

                yield return Timing.WaitForSeconds(interval);
            }
        }

        private void WriteTick(long timestamp, RoomType room, Vector3 pos, float yaw) =>
            writer.WriteLine(string.Format(
                CultureInfo.InvariantCulture,
                "{0}|{1}|{2:F4}|{3:F4}|{4:F4}|{5:F4}",
                timestamp, room, pos.x, pos.y, pos.z, yaw));

        private void WriteRoomChange(long timestamp, RoomType oldRoom, RoomType newRoom, Vector3 pos, float yaw) =>
            writer.WriteLine(string.Format(
                CultureInfo.InvariantCulture,
                "{0}|ROOM_CHANGE|{1}|{2}|{3:F4}|{4:F4}|{5:F4}|{6:F4}",
                timestamp, oldRoom, newRoom, pos.x, pos.y, pos.z, yaw));
    }
}
