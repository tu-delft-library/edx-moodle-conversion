import re
from abc import ABC, abstractmethod
from pathlib import Path

from ocw.fetcher import AssetFetcher
from ocw.utils import safe_vidkey

_YOUTUBE_ID_RE = re.compile(r"(?:youtu\.be/|youtube(?:-nocookie)?\.com/(?:embed/|watch\?v=|v/))([\w-]+)")


def youtube_id(url: str) -> str | None:
    """Return the video id from any YouTube link form, or `None` when `url` isn't one."""
    match = _YOUTUBE_ID_RE.search(url)
    return match.group(1) if match else None


def video_record(
    display_name: str,
    vidkey_source: str,
    urlname: str,
    videopagepath: str,
    *,
    youtubeid: str | None = None,
    edxvideoid: str | None = None,
    collegeramaid: str | None = None,
) -> dict:
    """Build the video-routing record both parsers hand to the vidrouter block."""
    return {
        "type": "video",
        "display_name": display_name,
        "vidkey": safe_vidkey(vidkey_source),
        "youtubeid": youtubeid,
        "edxvideoid": edxvideoid,
        "srtbaseid": edxvideoid,
        "tuddownloadid": None,
        "collegeramaid": collegeramaid,
        "urlname": urlname,
        "videopagepath": videopagepath,
    }


class BaseParser(ABC):
    """Define the normalised course data required by `MBZBuilder`.

    Source-specific subclasses populate these shared attributes from their own export or site
    format. The builder depends only on this contract, not on a source-specific parser.
    """

    def __init__(self, root: Path | str, fetcher: AssetFetcher | None = None) -> None:
        self.root = root
        self.fetcher = fetcher
        self.course_name: str = ""
        self.course_id: str = ""
        self.chapters: list[dict] = []
        self.static_files: dict[str, Path] = {}
        self.static_sources: dict[str, str] = {}
        self.syllabus_html: str | None = None
        self.syllabus_title: str = "Syllabus"
        self.readings: list[dict] = []
        self.reading_pages: list[dict] = []
        self.dedup_pages: list[dict] = []
        self.videos: list[dict] = []
        self.org: str = ""
        self.language: str = ""
        self.license: str = ""
        self.summary_html: str | None = None
        self.overview_summary_html: str | None = None
        self.instructors: list[dict] = []
        self.course_image_path: Path | None = None
        self.banner_image_path: Path | None = None

    @abstractmethod
    def parse(self) -> None:
        """Populate the normalised course data from the configured source."""
