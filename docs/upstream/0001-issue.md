# Draft issue for eo1bian/eo1bian (not posted)

**Title:** player-layers: with `source=auto`, the frame never returns to the server after falling back to its copy

**What happens**

With `server=` set, `source=auto` and a local copy on the frame (GitHub gallery or the server's offline copy),
the player falls back to the local copy after 3 failed polls, and then stays on it until the player restarts,
even when the server is back.

The most common way to hit it is a reboot: the player starts before Wi-Fi is up (`Errno 101 Network is
unreachable`), retries every second during the first 90 s, and falls back ~2 s after starting. From then on
the frame never streams from the server.

**Why** (`overlay/usr/local/lib/eo1/player-layers.py`, `Player.run()`, at 94cf068)

```python
if source == "github" or (source == "auto" and fails >= 3 and gallery.load()):
    st = gallery.state()
    ...
    if source == "auto" and fails >= 3 and fails % 6 == 0:
        raise RuntimeError("checking whether the server is back")
else:
    st = json.loads(self.get(self.base + "/api/frame/state?scr=1080x1920", timeout=8))
    fails = 0
```

While the copy plays successfully, `fails` is never incremented, so it stays at 3 and `fails % 6 == 0` never
becomes true. Even if it did, the check raises inside the copy branch and never polls the server, so `fails`
is never reset either: the `else` branch is unreachable once `fails >= 3`.

**Fix** (patch attached, tested on an EO1 with v1.1.2)

While on the copy with `source=auto`, look for the server every 30 s (time-based, independent of `fails`)
with a short 3 s timeout; when it answers, log "server reachable again: streaming from it" and go back to it.

Tested on the frame: server stopped → "playing the copy on the frame" after 6 s; server started again →
"server reachable again: streaming from it" 27 s later, playing the server's current item.

`player.py` (classic) has no local-copy fallback and is not affected.
