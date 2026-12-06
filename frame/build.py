#!/usr/bin/env python3
"""Builds patches/50-local.tar.gz for the EO1 and, with --install, puts it on the frame.

eo1bian unpacks every patches/*.tar.gz on its boot partition over the RAM overlay at each boot, in name order;
its own files come as 10-eo1.tar.gz and its updates replace only that. Ours comes after it and holds:

  usr/share/eo1/control.html            frame/src/control.html, coloured from the current Omarchy theme
  usr/local/lib/eo1/player-layers.py    eo1bian's own file with docs/upstream/0001 applied (source=auto looks
                                        for the server again); left out when eo1bian already has the fix

player-layers.py is taken from the frame's 10-eo1.tar.gz on every build, so after an eo1bian update run this
again: it stops if the fix no longer applies, rather than putting an old player over a new eo1bian.

  frame/build.py                 build frame/dist/50-local.tar.gz
  frame/build.py --install       build, write it to the boot partition and apply it now (no reboot)
"""

from __future__ import annotations

import argparse
import io
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PATCH = ROOT / "docs/upstream/0001-player-layers-recheck-server.patch"
THEME = Path.home() / ".local/state/omarchy/current/theme/colors.toml"
DIST = HERE / "dist/50-local.tar.gz"
ON_STICK = "/media/eo1usb/patches/50-local.tar.gz"
UPSTREAM_TAR = "/media/eo1usb/patches/10-eo1.tar.gz"
FIX_MARK = "SERVER_RECHECK_S"
# used when no Omarchy theme is found (Omarchy's "starship" theme)
DEFAULT_COLORS = {
    "mode": "dark",
    "accent": "#ff9f0a",
    "selection": "#3a3a3c",
    "muted": "#8e8e93",
    "background": "#1c1c1e",
    "darker_background": "#0e0e10",
    "lighter_background": "#2c2c2e",
    "foreground": "#f5f5f7",
    "red": "#ff5f4a",
    "cyan": "#a6dcef",
}


def ssh(frame: str, command: str, data: bytes | None = None) -> bytes:
    r = subprocess.run(
        ["ssh", "-4", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", frame, command],
        input=data,
        capture_output=True,
        timeout=180,
    )
    if r.returncode:
        sys.exit(f"on the frame: {command}\n{r.stderr.decode(errors='replace')}")
    return r.stdout


def colors(theme: Path) -> dict[str, str]:
    c = dict(DEFAULT_COLORS)
    try:
        c.update({k: str(v) for k, v in tomllib.loads(theme.read_text()).items()})
    except FileNotFoundError:
        print(f"no Omarchy theme at {theme}: using the default colours")
    return c


def control_page(theme: Path, server_ui: str) -> bytes:
    page = (HERE / "src/control.html").read_text()
    for k, v in {**colors(theme), "server_ui": server_ui}.items():
        page = page.replace(f"@@{k}@@", v)
    if "@@" in page:
        sys.exit("control.html: a placeholder has no value: " + page[page.index("@@") :][:40])
    return page.encode()


def player(frame: str) -> bytes | None:
    """eo1bian's player-layers.py from the frame's 10-eo1.tar.gz with the fix applied; None if it has it already."""
    src = ssh(frame, f"sudo -n tar -xOzf {UPSTREAM_TAR} ./usr/local/lib/eo1/player-layers.py")
    if FIX_MARK.encode() in src:
        print("eo1bian already has the server recheck: player-layers.py is left out")
        return None
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "player-layers.py"
        f.write_bytes(src)
        r = subprocess.run(
            ["patch", "--quiet", "--no-backup-if-mismatch", str(f), str(PATCH)], capture_output=True, text=True
        )
        if r.returncode:
            sys.exit(
                "the server-recheck fix no longer applies to this eo1bian's player-layers.py; update "
                f"{PATCH.relative_to(ROOT)} first.\n{r.stdout}{r.stderr}"
            )
        out = f.read_bytes()
    compile(out, "player-layers.py", "exec")  # a syntax error must never reach the frame
    return out


def tarball(files: dict[str, tuple[bytes, int]]) -> bytes:
    buf = io.BytesIO()
    now = int(time.time())
    with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.GNU_FORMAT) as tar:
        dirs = sorted({"/".join(p.split("/")[: i + 1]) for p in files for i in range(p.count("/"))})
        for name in dirs:
            ti = tarfile.TarInfo("./" + name)
            ti.type, ti.mode, ti.mtime = tarfile.DIRTYPE, 0o755, now
            tar.addfile(ti)
        for name, (data, mode) in sorted(files.items()):
            ti = tarfile.TarInfo("./" + name)
            ti.size, ti.mode, ti.mtime = len(data), mode, now
            tar.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frame", default="eo1@192.168.1.41", help="ssh login of the EO1")
    ap.add_argument("--server-ui", default="http://192.168.1.13:8090/", help="eo1bian-server's web UI")
    ap.add_argument("--theme", type=Path, default=THEME, help="an Omarchy colors.toml")
    ap.add_argument("--install", action="store_true", help="write to the boot partition and apply now")
    a = ap.parse_args()

    files = {"usr/share/eo1/control.html": (control_page(a.theme, a.server_ui), 0o644)}
    fixed = player(a.frame)
    if fixed is not None:
        files["usr/local/lib/eo1/player-layers.py"] = (fixed, 0o755)
    data = tarball(files)
    DIST.parent.mkdir(exist_ok=True)
    DIST.write_bytes(data)
    print(f"{DIST.relative_to(ROOT)}: {len(data)} bytes, {', '.join(files)}")
    if not a.install:
        return

    tmp = "/tmp/50-local.tar.gz"
    ssh(a.frame, f"cat > {tmp}", data)
    # on the boot partition (survives reboots), then over the running system: the page is read per request,
    # the player needs a restart
    ssh(a.frame, f"sudo -n eo1-stick-write --put {tmp} {ON_STICK} && sudo -n tar -xzf {tmp} -C / && rm -f {tmp}")
    if fixed is not None:
        ssh(a.frame, "sudo -n systemctl restart eo1-player")
    print(f"installed on {a.frame}: {ON_STICK}")


if __name__ == "__main__":
    main()
