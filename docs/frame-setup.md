# The EO1 frame as it is set up now

State as of 2026-12-04.

## Frame

| | |
|---|---|
| OS | eo1bian v1.1.2, Debian 12 (bookworm), **installed on the internal eMMC** (the USB stick is only for recovery now) |
| IP | `192.168.1.41` (DHCP; seen in UniFi). The Wi-Fi roams between UniFi access points and has dropped off the network for short stretches several times |
| SSH | `ssh eo1@192.168.1.41`. User **`eo1`**, key login only (`~/.ssh/id_ed25519` on this PC), passwordless `sudo` |
| Control page | `http://192.168.1.41:2324/#token=<code>`. Plain **http**. The code is in `/etc/eo1/eo1.conf` (`sudo sed -n 's/^token=//p' /etc/eo1/eo1.conf`) and in `state/token`. A link without the code makes the browser save the placeholder `eo1`, and every button then gives "Invalid token" |
| Rotation | `rotate=90` |
| Player | `player-layers.py` (compositor `layers`) |

**Paths on the frame:**

| Path | What it is |
|---|---|
| `/media/eo1usb` | eMMC boot partition (p1): `eo1.txt`, `state/` (token, deploy key, gallery.conf) |
| `/media/eo1gallery` | eMMC p6, 488 MB: the gallery copies (`eo1-github/`, `eo1-gallery/`), `uploads/` (phone pictures), `settings.json` (control page choices: albums, shuffle, edges…), `active` (which copy plays) |
| `/etc/eo1/eo1.conf` | The live config, written at boot by `eo1-config` from `eo1.txt` and `state/gallery.conf` |
| `/usr/local/lib/eo1/` | The eo1bian code: agent, players, gallery-sync |

**Logs:**
- `journalctl -u eo1-player`
- `journalctl -u eo1-gallery-sync`. It runs every minute from `eo1-gallery-sync.timer`.

## Gallery source: the server (GitHub retired 2026-12-06)

- **Frame setting:** `state/gallery.conf` holds `github_repo=` (empty), `github_branch=eo1` and
  `source=server`. It was cleared through the agent API with `repo=%20`, because the API drops empty values.
- **Offline copy:** `gallery-sync` now fetches `/api/frame/playlist` from the server into
  `/media/eo1gallery/eo1-gallery` (`active` = `eo1-gallery`). The first sync brought 23 pictures (10 MB). The
  timer still runs every minute, but it now asks the server instead of GitHub.
- **Removed:** `/media/eo1gallery/eo1-github` (473 MB; the partition was 100% full). The Remote's
  `control.json` route went with it; it was not in use.
- **GitHub:** the frame's deploy key was deleted and `chairman2s/eo1-gallery` archived (private, read-only).
- **History:** the GitHub gallery was the private repo `chairman2s/eo1-gallery` (local clone `~/eo1-gallery`,
  made from eo1bian's `gallery-template`). GitHub Actions built frame-ready files onto the `eo1` branch, and
  the frame fetched them with a read-only deploy key. At 247 MB (52 items) the build no longer fit the frame's
  488 MB storage, which was the main reason for the server project.

## Our patch: control page, fallback fix and wake (2026-12-06, wake 2026-12-08)

- **What it is:** `frame/build.py` builds `patches/50-local.tar.gz`, and `--install` writes it to the boot
  partition and applies it without a reboot.
- **What it holds:**
  - `frame/src/control.html`, in the same style as the server's web UI (light or dark with the phone). It keeps now showing, prev/screen/next,
    brightness, sleep, titles, connect a computer and software updates, and links to the server's web UI.
  - eo1bian's `player-layers.py` with `docs/upstream/0001` applied.
  - eo1bian's `agent.py` with `docs/upstream/0002` applied: a `wake` command, so an urgent notification can
    light a dark screen for a while without counting as switched on by hand.
- **Why it lasts:** at boot eo1bian unpacks every `patches/*.tar.gz` in name order (`/run/eo1-initramfs.txt`
  logs "patch applied"). Its updates replace only `10-eo1.tar.gz`.
- **After an eo1bian update:** run `frame/build.py --install` again. It takes `player-layers.py` and `agent.py`
  from the new `10-eo1.tar.gz` and stops if a fix no longer applies, or leaves a file out if eo1bian already has
  its fix. Restarting the agent would light a dark screen, so `--install` marks it as off by hand for those few
  seconds.
- **Undo:** `sudo eo1-stick-write sh -c 'rm /media/eo1usb/patches/50-local.tar.gz'`, then reboot.
- With the fix in place the frame runs `source=auto` again. The first reboot after installing went straight to
  the server, and the patch was applied.
- `frame/upstream/` holds eo1bian v1.1.2's `control.html` and `player-layers.py`, for comparison.

## Pointing the frame at the server (when it exists)

1. Add `server=http://192.168.1.13:8090/frame` to `/media/eo1usb/eo1.txt`.
   - Use `sudo`, or the frame's own `eo1-stick-write` helper, which writes to the boot partition safely.
   - `eo1-config` reads `eo1.txt` only at boot, so reboot afterwards: `sudo reboot`.
2. With `source=auto` the player now streams from the server, and uses its local copy only after 3 failed
   polls.
3. **After a few days of reliable play** (see [ADR 0001](adr/0001-server-offline-copy-replaces-github-gallery.md)),
   stop using GitHub: clear the repo on the control page (GitHub gallery → empty repo). That lets
   `gallery-sync` use the server's `/api/frame/playlist` for the offline copy.
   - **To remove** the frame's access to the repo: `gh repo deploy-key list` / `gh repo deploy-key delete <id>`
     in `~/eo1-gallery`.
   - Remove `/media/eo1gallery/eo1-github/` from the frame to free its ~359 MB, and archive the repo
     (`gh repo archive chairman2s/eo1-gallery`) rather than delete it.
   - The control page's "each picture" time and album card no longer apply: the server's web UI sets them.
4. **Undo:** remove the `server=` line and reboot.

## Sources

- The eo1bian repo, cloned for this investigation at commit `94cf068`: https://github.com/eo1bian/eo1bian
- The frame's installed code, under `/usr/local/lib/eo1/` (v1.1.2).
- The original Electric Objects art rescued from the frame: `~/Pictures/eo1/`. Its `README.txt` says the
  files are 1080×1920 portrait and that the artists' rights still apply.
