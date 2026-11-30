using System;
using Tizen.NUI;
using Tizen.NUI.BaseComponents;

namespace OmegaTube.Ui
{
    internal sealed class MusicUpNext
    {
        private readonly View card;
        private readonly TextLabel title, detail;
        private long shownAt = -1;
        private DateTime next = DateTime.MinValue;
        private bool visible;
        public MusicUpNext(View root, string asset)
        {
            card = new View { Size = new Size(620,258), Position = new Position(80,55), BackgroundColor = Color.Transparent };
            card.Add(new ImageView { ResourceUrl = asset, Size = new Size(620,258) });
            title = Widgets.Bold(Widgets.Label("DAQUI A POUCO", 24, Color.White, 400, 35));
            title.Position = new Position(126,66);
            detail = Widgets.Bold(Widgets.Label("", 32, Color.White, 420, 90));
            detail.Position = new Position(104,103);
            detail.MultiLine = true;
            foreach(var label in new[]{title,detail}) { label.HorizontalAlignment = HorizontalAlignment.Center; label.VerticalAlignment = VerticalAlignment.Center; card.Add(label); }
            root.Add(card); Hide();
        }
        public void Hide() { card.Hide(); visible = false; shownAt = -1; }
        public bool Poll(bool eligible,long position,long remaining,MusicClip upcoming)
        {
            if (!eligible || upcoming == null || remaining < 10000) { Hide(); return false; }
            if (visible) {
                if (position-shownAt >= 8000 || position<shownAt) { Hide(); return false; }
                return true;
            }
            if (position < 25000 || DateTime.UtcNow < next || remaining < 20000) return false;
            detail.Text = upcoming.Artist + "\n" + upcoming.Title;
            detail.PixelSize = detail.Text.Length>55?24:32;
            card.Show(); visible = true; shownAt=position; next=DateTime.UtcNow.AddMinutes(5);
            return true;
        }
    }
}
