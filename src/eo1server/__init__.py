"""eo1bian-server: streams portrait pictures and videos to an Electric Objects EO1 frame running eo1bian."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("eo1bian-server")
except PackageNotFoundError:  # running from a source tree
    __version__ = "0.0.0"
