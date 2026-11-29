using System;
using System.IO;

namespace Launcher.Core
{
    // Opt-in: the owner's Home press opens a music background, not a replacement for active TV on idle.
    internal static class MusicHome
    {
        public const string EnabledPath = "/opt/usr/home/owner/share/vetro-music-home.enabled";
        private static readonly string[] Clips = { "hTWKbfoikeg", "eVTXPUF4Oz4", "YlUKcNNmywk", "TR3Vdo5etCQ", "yKNxeF4KMsY", "4fndeDfaWCg" };
        private static readonly Random Random = new Random();
        public static bool Enabled() { return File.Exists(EnabledPath); }
        public static string Command(bool idleOnly)
        {
            string id = Clips[Random.Next(Clips.Length)];
            string read = "f=$(vconftool get memory/appfw/current_fullscreen_appid 2>/dev/null); ";
            string guard = idleOnly
                ? "case \"$f\" in *\"value = com.samsung.tv.csfs (\"*) ;; *) exit 0;; esac; "
                : "case \"$f\" in *\"value = com.samsung.tv.cobalt-yt (\"*) exit 0;; esac; ";
            return "( " + read + guard + "/usr/bin/app_launcher -s com.samsung.tv.cobalt-yt -u 5001 USERDATA ' --base_url=https://www.youtube.com/tv --dial_name=YouTube --use_eden --start_frag=#/watch?v=" + id + "' ) >/dev/null 2>&1 &";
        }
    }
}
