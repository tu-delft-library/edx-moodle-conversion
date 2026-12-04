import html
import re
import tarfile
from pathlib import Path

import pytest

from ocw.converter import MBZBuilder
from ocw.fetcher import AssetFetcher
from ocw.parser.olx import Course
from ocw.url_audit import audit_mbz, report
from tests.real_courses.courses import KNOWN_EMPTY_WIDGETS, KNOWN_HITS, course_id

pytestmark = pytest.mark.real_courses

_EMPTY_WIDGET = "Sorry, there don't seem to be any downloads"
_YOUTUBE_SOURCE_RE = re.compile(
    r'youtu\.be/|youtube(?:-nocookie)?\.com/|youtube_id_1_0="[^"]+"|youtube="[^"]*:[^"]+"'
)


def _empty_widget_pages(mbz: Path) -> set[str]:
    with tarfile.open(mbz) as tar:
        return {
            m.name
            for m in tar.getmembers()
            if m.isfile()
            and m.name.endswith(".xml")
            and _EMPTY_WIDGET in html.unescape(tar.extractfile(m).read().decode())
        }


def _videos_with_youtube_source(root: Path) -> set[str]:
    """url_names of video XMLs that point at YouTube anywhere, `html5_sources` included."""
    return {
        p.stem
        for p in (root / "video").glob("*.xml")
        if _YOUTUBE_SOURCE_RE.search(html.unescape(p.read_text(encoding="utf-8")))
    }


def test_olx_course_only_widget_and_video_urls(root, tmp_path, asset_cache):
    course = Course(root, fetcher=AssetFetcher(asset_cache))
    course.parse()
    cid = course_id(root)
    known = KNOWN_HITS.get(cid, set())
    hits = []
    empty_widgets: set[str] = set()
    for authora in (True, False):
        out = tmp_path / f"course_{authora}.mbz"
        MBZBuilder(course, authora=authora).build(out)
        hits += [h for h in audit_mbz(out) if h.url not in known]
        if authora:
            empty_widgets = _empty_widget_pages(out) - KNOWN_EMPTY_WIDGETS.get(cid, set())
        out.unlink()
    youtube = _videos_with_youtube_source(root)
    lost_videos = sorted(v["urlname"] for v in course.videos if v["urlname"] in youtube and not v["youtubeid"])

    problems = []
    if hits:
        problems.append(report(sorted(set(hits), key=lambda h: (h.member, h.url))))
    if empty_widgets:
        problems.append("empty download widgets on:\n" + "\n".join(sorted(empty_widgets)))
    if lost_videos:
        problems.append("YouTube source in OLX but no youtubeid:\n" + "\n".join(lost_videos))
    assert not problems, "\n\n".join(problems)
