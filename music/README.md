# Vetro Music (0.2.0, experimental)

A separate Samsung Tizen widget for official music videos of 1990-2009. The seed
catalog contains 15 curated clip links (not a verified MTV broadcast archive).
No video or audio files, downloaders, proxies or ad-block scripts are included.
The official YouTube player keeps its own controls and may show ads. Playback
depends on rights-holder embedding permissions and device support.

Build from this folder: python build.py. Sign locally with Apps2Samsung.
Never commit signing files. Install alongside Vetro, not as its replacement.
Vetro's dock discovers installed apps. Start Music from the dock; use Home to
test whether the native overlay remains above playback. The app stops its
player on visibility loss. Do not start Music automatically over Netflix or
other playback until foreground/overlay transitions are verified on hardware.
The embedded player may reject widget origins; test actual playback first.

The catalog year is the song/album era, not the upload date. Added clips were checked against official video titles or corroborating artist/metadata pages; MTV airplay is not independently verified for every clip. Actual embedding and playback are not yet verified on Tizen.
