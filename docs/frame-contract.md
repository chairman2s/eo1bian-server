# The EO1 frame's server contract

What an eo1bian frame expects from a "server" on the LAN. eo1bian has no written spec for this. Everything here
was read from the frame's own code: eo1bian **v1.1.2** as installed on the frame, and the eo1bian repository at
commit `94cf068` (2026-11-26). The code lives in `overlay/usr/local/lib/eo1/` in the repository, and in
`/usr/local/lib/eo1/` on the frame.

| File | What it does |
|---|---|
| `player-layers.py` | The player this frame runs (`compositor=layers`, the default). It polls the server. |
| `player.py` | The fallback player (`compositor=classic`). It uses the same contract. |
| `gallery-sync.py` | Copies a playlist to the frame's own storage, for offline use. |
| `agent.py` | The control page on port 2324. It forwards next/prev and probes `/healthz`. |
| `/usr/local/bin/eo1-config` | Runs at boot and turns `eo1.txt` into `/etc/eo1/eo1.conf`. |
| `gallery-template/build.py` | Proves which file formats the frame plays. |

## How the frame finds the server

- **Setting:** `server=` in `eo1.txt` on the frame's boot partition. Once installed to internal memory, that
  is eMMC p1, mounted at `/media/eo1usb`. `eo1-config` copies it into `/etc/eo1/eo1.conf` **at boot**, so a
  change needs a reboot. For an http server, edit `eo1.txt` by hand: the control page's "pair" command
  only accepts `https://` addresses, and it belongs to the ntfy remote.
- **Example:** `server=http://zimacube.local:8090/frame`
- **Base URL:** everything after `/frame` is cut off (`c["server"].split("/frame")[0]`), so the base here is
  `http://zimacube.local:8090`. Every URL the server returns is **relative to that base**: the player
  calls `self.base + url`.
- **`source` setting** (`eo1.conf`, `state/gallery.conf`): `auto` (the default), `server` or `github`.
  - With `auto` and a server set, the player streams from the server.
  - After **3 failed polls** it switches to the frame's local copy, if there is one. Every 6th failure it
    tries the server again.
  - `player-layers.py` `run()`, around lines 785–850.
- **No server:** if `server=` is empty, the player only plays the local gallery and phone uploads.

## Endpoints the server must provide

### `GET /healthz`
Must return **200**. `agent.py` `server_reachable()` calls it with a 3 s timeout, on the server's
scheme://host:port and ignoring the `/frame` path. The control page's next/prev buttons use it to decide
between the server and the local slideshow.

### `GET /api/frame/state?scr=1080x1920`
The player polls this. The timeout is 8 s and the interval is set by the response. The frame expects this
JSON:

```json
{
  "item": {
    "id": "abc123",
    "type": "image",
    "title": "Optional title",
    "url": "/media/img/abc123.jpg",
    "native": {"url": "/media/vid/abc123.mp4"},
    "poster": "/media/img/abc123.poster.jpg"
  },
  "next": {"type": "image", "url": "/media/img/def456.jpg"},
  "transition": 3,
  "poll_ms": 10000,
  "remaining_ms": 42000,
  "blank": false
}
```

**Top-level fields:**

| Field | Meaning |
|---|---|
| `item` | What should be on screen now. |
| `next` | The player prefetches it while `item` shows (images only). |
| `transition` | Cross-fade in seconds. |
| `poll_ms` | How soon to poll again. The minimum is 2 s. |
| `remaining_ms` | Time left on this item. The player polls again at `remaining_ms + 300 ms` if that is sooner than `poll_ms`. |
| `blank` | If true, the screen goes black and `item` is ignored. |

**Fields of `item`:**

| Field | Meaning |
|---|---|
| `id` | Any string. |
| `type` | `"image"` (or missing), `"video"` or `"gif"`. |
| `title` | Drawn on the picture only if titles are switched on on the frame's control page. |
| `url` | For images: the picture to show. |
| `native.url` | For videos: the frame-ready MP4 (format below). If it is missing, the player shows `poster` instead, or nothing. It keeps checking, so a video can show up once transcoding is done. |
| `poster` | For videos: a still picture, used for the cross-fade and if the video fails to play. |

**How the player handles it:**
- **Timing:** the **server owns the timing.** The player shows whatever `item` is and changes only when
  `id`/`url`/`native.url` change. Its change key is `"%s|%s|%s" % (id, url, native)`.
- **Next/previous:** the player has no next/prev of its own in server mode. The server must advance the
  playlist itself, by wall-clock time.

### `POST /api/now/next` and `POST /api/now/prev`
The control page's ⏭/⏮ buttons send these with an empty body, if `/healthz` answers. The agent then sends
the player SIGUSR1 so it polls at once. The server should move the playlist and restart that item's timer.
(`agent.py` around line 1283.)

### `GET /api/frame/playlist?scr=1080x1920` (optional, offline copy)
`gallery-sync.py` `from_server()` runs every minute and copies this playlist into
`/media/eo1gallery/eo1-gallery/`, so the frame can keep playing when the server is down.

```json
{
  "items": [
    {"id": "abc123", "type": "image", "title": "…", "duration": 60,
     "url": "/media/img/abc123.jpg", "size": 812345},
    {"id": "def456", "type": "video", "title": "…", "effective_duration": 60,
     "native": {"url": "/media/vid/def456.mp4"}, "poster": "/media/img/def456.poster.jpg", "size": 7012345}
  ],
  "source": {"name": "zimacube", "shuffle": true},
  "transition": 3
}
```

- **Missing files:** items with no `url` (images) or no `native.url` (videos) are skipped until the next run.
- **Filenames:** the local copy uses the **basename** of each URL, so basenames must be unique.
  Content-hash names are best: a changed file then gets a new name and is downloaded again.
- **Running out of space:** the sync stops downloading once less than ~20 MB would be free, and logs "skipping
  (no space)". A large server playlist therefore gives a **partial** offline copy and never fills the
  storage. See `docs/design.md` for how to keep the offline copy small on purpose.
- **GitHub gallery takes priority:** if the frame also has a GitHub gallery (`github_repo` and a deploy key),
  `gallery-sync.py` syncs **that** and never calls `/api/frame/playlist`. In that case the GitHub copy is
  the offline fallback.

## File formats the frame plays

These are copied from what `gallery-template/build.py` produces. Those files are known to play on this frame.

**Pictures:**
- Upright portrait JPEG, ideally exactly **1080×1920**, sRGB, quality ~92.
- The player fits any size: it scales to fit and fills the empty edges with a blurred copy of the picture,
  a mat or black bars, as set on the control page.
- The player applies `exif_transpose`, but the server should still send pixels already turned upright.
- Exact-size files decode fastest on the frame's slow processor (an i.MX6 A9).

**Videos (`native.url`):**
- H.264 **Main** profile, level 4.1, `yuv420p`, at most 30 fps, no audio, `+faststart`.
- **Exactly 1920×1080**, with the portrait picture **turned 90° clockwise** (`ffmpeg -vf transpose=1`). That
  is the panel's raw landscape orientation, and the player does **not** rotate videos.
- `build.py` scales with `force_original_aspect_ratio=decrease` and pads to 1920×1080 with black.
- Keyframe every 2 s (`-g fps*2`). `build.py` also uses `-crf 24`, `-maxrate 10M`, `-preset slow`. It
  originally used `crf 19`, which made files about 1.6× larger with no visible gain.
- Clips shorter than 12 s are repeated into one file of at least 12 s (`MIN_LOOP_S`), so short loops don't
  flicker.
- **Check the rotation direction:** `player.py`'s docstring says "rotated 90 deg CCW". But `build.py` uses
  `transpose=1` (clockwise), and those files play correctly on this frame with `rotate=90`. Follow `build.py`,
  and test one video before transcoding everything.
- The player downloads each video whole into a 128 MB RAM disk, keeping the current one and the next. That
  gives a **practical limit of about 25–40 MB per video.**

**Video posters:**
- The first frame, upright, as a JPEG no bigger than 1080×1920. `build.py` makes it with
  `transpose=2` on the transcoded file.

**GIFs:** send them as `type: "video"` (or `"gif"`), transcoded to MP4 like any other video.

**Files that fail:** an MP4 with a single frame (`nb_frames=1`, no duration) made `build.py`'s poster step fail.
Probe each file first, and treat single-frame "videos" as pictures.
