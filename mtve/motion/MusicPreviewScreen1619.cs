using System;
using System.Threading.Tasks;
using Tizen.NUI;
using Tizen.NUI.BaseComponents;

namespace OmegaTube.Ui
{
    // Local-only preview. This screen never requests YouTube or changes the clip queue.
    internal sealed class MusicPreviewScreen : Screen
    {
        private readonly string[] files = {
            "video/mtve-qa-ident.mp4", "video/mtve-qa-flashback.mp4",
            "video/mtve-qa-volume.mp4", "video/mtve-qa-mix-brasil.mp4"
        };
        private readonly string[] titles = { "MTVE ident Full HD", "Flashback", "Volume Maximo", "Mix Brasil" };
        private readonly TextLabel info;
        private VideoView video;
        private Timer timeout;
        private int selected, token;
        private bool active;
        private volatile bool finished;
        private bool preparing;
        private readonly Func<Task> waitForRelease;
        public MusicPreviewScreen(App app, Func<Task> waitForRelease) : base(app)
        {
            this.waitForRelease = waitForRelease;
            Root.BackgroundColor = Color.Black;
            info = Widgets.Label("", 38, Color.White, 1720, 140);
            info.Position = new Position(100, 430);
            info.MultiLine = true;
            Root.Add(info);
        }
        private static string Asset(string path) => System.IO.Path.Combine(Tizen.Applications.Application.Current.DirectoryInfo.Resource, path);
        public override void OnShow() { active = true; Menu(); }
        public override void OnResume() { active = true; Menu(); }
        public override void OnPause() { active = false; Stop(); }
        public override void OnHide() { active = false; Stop(); }
        private void Stop()
        {
            token++;
            preparing = false;
            timeout?.Stop(); timeout = null;
            var old = video; video = null;
            if (old != null) {
                try { old.Stop(); } catch {}
                try { Root.Remove(old); old.Dispose(); } catch {}
            }
        }
        private void Menu()
        {
            info.Text = titles[selected] + "\nEsquerda/Direita: escolher | OK: testar | Voltar: sair";
            info.Show();
        }
        private void Play()
        {
            Stop();
            if (!active) return;
            int mine = token;
            finished = false;
            info.Hide();
            preparing = true;
            UiGuard.Fire("MTVE.PreviewPrepare", async () => {
            try {
                await waitForRelease();
                if (!active || token != mine) return;
                preparing = false;
                video = new VideoView { Size = new Size(1920,1080), Position = new Position(0,0),
                    ResourceUrl = Asset(files[selected]), Looping = false, Muted = false, Underlay = false };
                Root.Add(video);
                video.Finished += (s,e) => { if (active && token == mine) finished = true; };
                timeout = new Timer(100);
                var elapsed = System.Diagnostics.Stopwatch.StartNew();
                timeout.Tick += (s,e) => UiGuard.Tick("MTVE.Preview", () => {
                    if (!active || token != mine) return false;
                    if (finished || elapsed.ElapsedMilliseconds >= 12000) {
                        NativeCore.Log("MTVE QA local " + titles[selected] + (finished ? " FINISHED" : " TIMEOUT"));
                        Stop(); Menu(); return false;
                    }
                    return true;
                });
                NativeCore.Log("MTVE QA local " + titles[selected] + " PLAY");
                video.Play(); timeout.Start();
            } catch (Exception e) {
                NativeCore.Log("MTVE QA local error " + e.GetType().Name);
                if (active && token == mine) { Stop(); Menu(); }
            }
            });
        }
        public override bool OnKey(string key)
        {
            if (key == "XF86Back" || key == "Escape") {
                if (video != null || preparing) { Stop(); Menu(); return true; }
                return false;
            }
            if (video != null || preparing) return true;
            if (key == "Left") selected=(selected+files.Length-1)%files.Length;
            else if (key == "Right") selected=(selected+1)%files.Length;
            else if (key == "Return" || key == "Enter") { Play(); return true; }
            Menu(); return true;
        }
    }
}
