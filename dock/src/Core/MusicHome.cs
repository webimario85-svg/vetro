using System.IO;

namespace Launcher.Core
{
    // Explicit Home press only: never start music over another app on idle.
    internal static class MusicHome
    {
        public const string EnabledPath = "/opt/usr/home/owner/share/vetro-music-home.enabled";
        public const string AppId = "org.vetromusic.native";
        public static bool Enabled() { return File.Exists(EnabledPath); }
        public static string Command()
        {
            return "( f=$(vconftool get memory/appfw/current_fullscreen_appid 2>/dev/null); case \"$f\" in *\"value = " + AppId + " (\"*) exit 0;; esac; /usr/bin/app_launcher -s " + AppId + " ) >/dev/null 2>&1 &";
        }
    }
}