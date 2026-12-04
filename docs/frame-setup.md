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

## Current gallery source: GitHub

- **Repo:** private repo `chairman2s/eo1-gallery`, with a local clone at `~/eo1-gallery`. It was made from
  eo1bian's `gallery-template`.
- **Build:** GitHub Actions builds frame-ready files onto the `eo1` branch. The frame fetches that branch
  with git over SSH, using a **read-only deploy key** that the frame generated: `state/github-deploy` and
  `state/github_known_hosts`. Those host keys came from `api.github.com/meta`. No token is used.
- **Albums:** `gallery.json` has `"albums": ["Christmas", "Own"]`. The build quality was changed to
  `crf 24` in that repo's `build.py`.
- **Size:** the Christmas build was 181 MB and took 359 MB on the frame. After 6 more videos and the "Own"
  album were added, the build is **247.3 MB** (52 items). That is over the ~200 MB guideline: the frame needs
  about twice that, and its storage is 488 MB in total, so this build is not expected to fit. This is the main
  reason for the server project.
- **Frame setting:** `state/gallery.conf` holds `github_repo=chairman2s/eo1-gallery`, `github_branch=eo1`
  and `source=auto`.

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
