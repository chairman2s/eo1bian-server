# The server's picture-only offline copy replaces the GitHub gallery

The frame used to get its art from a GitHub gallery (`chairman2s/eo1-gallery`), which it keeps as a packed git
copy plus the files: about twice the built size on 488 MB of storage, so a 247 MB build no longer fits. The
frame now streams from eo1bian-server, and when the server is unreachable it plays an **offline copy** the
server provides: pictures only, from switched-on albums, within a ~150 MB budget. No videos are kept offline.
The GitHub gallery is dropped (repo archived, deploy key removed, `eo1-github/` deleted from the frame) once the
server has run reliably for a few days; until then it stays as the fallback.

## Considered options

- **Keep the GitHub gallery as the offline fallback.** eo1bian's `gallery-sync.py` gives a GitHub gallery
  priority and then never asks the server for an offline copy, so the two can't be mixed; the gallery would
  have to be trimmed and maintained separately, with videos alone eating the storage.
- **Offline copy of everything.** Videos are 5–15 MB each against ~0.3–1 MB for a picture; the sync just stops
  at ~20 MB free, so the frame would end up with a partial, full-storage copy.
- **No offline copy.** The NAS is always on and the frame's Wi-Fi drops are short (under the player's 3 failed
  polls), but a real outage would leave the frame stuck on one item.

## Consequences

- During an outage the frame shows a still slideshow, never videos. This is deliberate, not a bug.
- Clearing the repo on the frame's control page is what lets `gallery-sync.py` start fetching
  `/api/frame/playlist`; with a repo still set, the server's offline copy is never fetched.
- **Blocked by an eo1bian bug (2026-12-04):** with `source=auto` the frame never returns from a local copy to
  the server (see `docs/upstream/0001-issue.md`). Until the fix ships, the frame runs with `source=server` and
  uses no offline copy at all.
