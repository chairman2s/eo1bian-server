"""Making renditions: what the frame is actually sent. Recipes follow eo1bian's gallery-template build.py,
which is known to play on the frame (see docs/frame-contract.md, "File formats the frame plays").

Owned by the media work. Contract:

    render(src: Path, info: MediaInfo, cache_dir: Path, key: str, nice: int = 10) -> Rendition
        PICTURE -> cache_dir/img/<key>.jpg: upright, sRGB, exactly fits 1080×1920 (scaled to fit, never cropped;
                   NOT padded: the frame fills the edges itself), quality 92, 4:4:4, first frame of anything.
        VIDEO   -> cache_dir/vid/<key>.mp4: H.264 Main 4.1 yuv420p, exactly 1920×1080, portrait picture turned 90°
                   clockwise (transpose=1) after the source's own rotation is applied, padded black, ≤30 fps,
                   no audio, keyframe every 2 s, crf 24, maxrate 10M, +faststart; clips shorter than 12 s are
                   repeated to at least 12 s.
                   plus cache_dir/img/<key>.poster.jpg: first frame of the rendition, upright (transpose=2),
                   no bigger than 1080×1920.
        Files appear atomically (written to a temp name, then os.replace). Directories are created as needed.
        ffmpeg runs at the given niceness. Raises RenderError(detail) on failure, leaving no partial files.
        Rendition.file/poster are relative to cache_dir ("vid/<key>.mp4", "img/<key>.poster.jpg").
"""
from __future__ import annotations

from pathlib import Path

from .models import MediaInfo, Rendition


class RenderError(Exception):
    """A rendition could not be made. str(e) is a short reason for people."""


def render(src: Path, info: MediaInfo, cache_dir: Path, key: str, nice: int = 10) -> Rendition:
    raise NotImplementedError
