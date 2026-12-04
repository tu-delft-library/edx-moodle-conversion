"""One place that decides how a static file ref is found, named and kept, for the MBZ and the zip.

A static file ref is a placeholder (`/static/<name>` or `@@PLUGINFILE@@/<name>`) the parser leaves in the
html for a file it has bundled. The builders turn it into a real file link. The patterns that match
source urls (edX `asset-v1` / `c4x`) are not refs yet and live in `ocw/utils.py`.
"""

import re

from ocw.utils import _UNSAFE_FILENAME_RE

STATIC_REF_RE = re.compile(r"(?:/static/|@@PLUGINFILE@@/)([^\"'>\s)#?]+)")

# Fetched like any asset, but only the MBZ ships them (course image, banner and licence badge).
ASSET_BLACKLIST = (
    re.compile(r"^88x31\.png$"),
    re.compile(r"^featured-Image\.[a-z]+$"),
)

# Video/Subtitles download links, in the inlined widget or typed under a video (`video-tracks`): the only places a
# platform URL may stay a link.
WIDGET_MEDIA_LINKS = (
    ".TUD_box_download .video-download a[href], .TUD_box_download .subtitle-download a[href], "
    ".video-tracks a[href$='.mp4'], .video-tracks a[href$='.srt']"
)


def static_refs(html: str) -> list[str]:
    return STATIC_REF_RE.findall(html)


def is_skipped_asset(name: str) -> bool:
    return any(pattern.search(name) for pattern in ASSET_BLACKLIST)


def asset_name(name: str) -> str:
    return _UNSAFE_FILENAME_RE.sub("_", name)
