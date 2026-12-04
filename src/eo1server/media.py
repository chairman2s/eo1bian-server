"""Probing source files and deciding whether they may play (the portrait rule, the too-long rule).

Owned by the media work. Contract (other modules rely on exactly this):

    probe(path: Path) -> MediaInfo
        Reads a source file with Pillow (pictures, GIF, animated webp, HEIC) or ffprobe (videos).
        - width/height are as DISPLAYED: EXIF orientation applied to pictures; for videos the display matrix
          rotation (stream side data) or the legacy `rotate` tag applied (90/270 swaps width and height).
        - kind: VIDEO for videos and for animations with more than one frame (GIF, animated webp/png);
          PICTURE for stills, and for any "video" or animation that has only one frame.
        - duration/fps filled for VIDEO.
        Raises UnreadableError(detail) for unknown types, zero-length files, and anything that cannot be decoded.

    check(info: MediaInfo, limits: Limits) -> Rejection | None
        Pure. NOT_PORTRAIT for landscape or square ("landscape 4032×3024", "square 1080×1080");
        TOO_LONG for a VIDEO whose duration exceeds limits.max_video_seconds ("2 min 14 s, the limit is 60 s").
        None when the file may play. (The rendition-size limit is checked after rendering, see render.py.)

    is_candidate(name: str) -> bool
        Whether a filename looks like something worth probing (by extension, case-insensitive). Hidden files
        (leading "."), AppleDouble "._*" files and SMB temp files are never candidates.
"""
from __future__ import annotations

from pathlib import Path

from .config import Limits
from .models import MediaInfo, Rejection


class UnreadableError(Exception):
    """The file cannot be used: unknown type, empty, or undecodable. str(e) is a short reason for people."""


def is_candidate(name: str) -> bool:
    raise NotImplementedError


def probe(path: Path) -> MediaInfo:
    raise NotImplementedError


def check(info: MediaInfo, limits: Limits) -> Rejection | None:
    raise NotImplementedError
