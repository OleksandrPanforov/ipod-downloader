# iPod Downloader

A minimal desktop app for one job: download music from YouTube (single tracks,
playlists, or whole channels) as m4a/mp3 with embedded metadata and cover art,
ready to sync to an iPod Classic 5.5g.

## Usage

1. Download the latest `IpodDownloader.exe` from the
   [Releases](https://github.com/OleksandrPanforov/ipod-downloader/releases) page.
2. Paste a YouTube link, pick a destination folder, choose m4a (default) or mp3.
3. Click **Download**. Use **Logs** to watch yt-dlp output, **Stop** to cancel.

The window starts in **simple mode** (single link, m4a only). Flip the
**Advanced** switch for queue import, mp3, and logs. Queue text uses sections
`=== F:\path\Genre ===` followed by one link per line; each link downloads to
its section's folder, up to 3 links in parallel.

The downloaded files land in the destination folder with title, artist, album,
track number, and cover art embedded, so iTunes (or Rockbox, which reads the
folder directly) picks everything up.

## Development

```bash
python -m venv .venv
.venv\Scripts\activate        # or: source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest tests -q
PYTHONPATH=src python -m ipoddrop.main
```

## Building the exe locally

```bash
pip install -r requirements-dev.txt
# put an ffmpeg binary in ./ffmpeg-bin/ffmpeg.exe (or set IPODDROP_FFMPEG)
pyinstaller ipoddrop.spec --noconfirm --clean
```

## Releases

Push a tag to trigger the pipeline, which runs the tests, builds
`IpodDownloader.exe` on Windows, and publishes it to the Releases page:

```bash
git tag v1.0.0
git push origin v1.0.0
```

## Note

Downloading YouTube content may conflict with YouTube's Terms of Service.
Use this tool for content you have the rights to download.
