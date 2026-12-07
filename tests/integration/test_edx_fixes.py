"""OLX → MBZ end to end for the download widget and video sources: the 2026-12-03 fixes (encoded download ids,
`html5_sources` videos) and the older cases that were only unit tested."""

import html
import tarfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from xml.etree import ElementTree as ET

from ocw.converter import MBZBuilder
from ocw.parser.olx import Course
from tests.builders import Chapter, HtmlComponent, OLXFixtureBuilder, Sequential, Vertical, VideoComponent
from tests.download_tool_pages import tool_page_html

_ID = "Week 1/Lecture 1"
_NO_DOWNLOADS = '<div class="TUD_box_download"><p>Sorry, there don\'t seem to be any downloads..</p></div>'


class _ToolServer:
    """Answers like the real tool server: the widget for a known id, "no downloads" otherwise."""

    def __init__(self, tmp_path: Path, known: tuple[str, ...] = (_ID,), slides: bool = True, up: bool = True):
        self._dir = tmp_path / "assets"
        self._dir.mkdir()
        self._known = known
        self._slides = slides
        self._up = up
        self.text_calls: list[str] = []

    def fetch_text(self, url: str) -> str | None:
        self.text_calls.append(url)
        if not self._up:
            return None
        path = parse_qs(urlparse(url).query)["path"][0]
        return tool_page_html(path, slides=self._slides) if path in self._known else _NO_DOWNLOADS

    def fetch(self, url: str) -> Path:
        dest = self._dir / url.rsplit("/", 1)[-1]
        dest.write_bytes(b"%PDF-1.4")
        return dest


def _build(tmp_path: Path, components: list, fetcher=None) -> tarfile.TarFile:
    b = OLXFixtureBuilder(tmp_path / "course")
    b.chapters = [Chapter("ch1", "Ch 1", [Sequential("s1", "S1", [Vertical("v1", "V1", components)])])]
    course = Course(b.build(), fetcher=fetcher)
    course.parse()
    out = tmp_path / "out.mbz"
    MBZBuilder(course).build(out)
    return tarfile.open(out)


def _pages(tar: tarfile.TarFile) -> str:
    return html.unescape(
        "".join(tar.extractfile(m).read().decode() for m in tar.getmembers() if m.name.endswith("page.xml"))
    )


def _vidrouter(tar: tarfile.TarFile) -> list[ET.Element]:
    return ET.parse(tar.extractfile("course/course.xml")).getroot().findall(".//plugin_local_vidrouter_course/video")


def _page(content: str) -> HtmlComponent:
    return HtmlComponent("pg1", "Page 1", content=content)


# 1. encoded download ids


def test_encoded_dframe_id_inlines_widget_with_slides(tmp_path):
    with _build(tmp_path, [_page('<iframe class="dframe" data-downloadid="Week%201/Lecture%201"></iframe>')],
                _ToolServer(tmp_path)) as tar:
        pages = _pages(tar)

    assert "Sorry, there don" not in pages
    assert "other-download" in pages
    assert "@@PLUGINFILE@@/Lecture 1-slides.pdf" in pages


def test_encoded_inline_box_id_inlines_widget(tmp_path):
    content = '<div class="TUD_box_download" data-downloadid="Week%201/Lecture%201" data-videotype=".mp4"></div>'
    with _build(tmp_path, [_page(content)], _ToolServer(tmp_path)) as tar:
        pages = _pages(tar)

    assert "Sorry, there don" not in pages
    assert "video-download" in pages


def test_plain_dframe_id_still_inlines_widget(tmp_path):
    with _build(tmp_path, [_page('<iframe class="dframe" data-downloadid="Week 1/Lecture 1"></iframe>')],
                _ToolServer(tmp_path)) as tar:
        pages = _pages(tar)

    assert "Sorry, there don" not in pages
    assert "video-download" in pages


# 2. video sources


def test_html5_sources_video_reaches_vidrouter_block(tmp_path):
    video = VideoComponent("vid1", "Video 1", youtube_id=None, html5_sources=[" https://youtu.be/dQw4w9WgXcQ "])
    with _build(tmp_path, [_page("<p>intro</p>"), video]) as tar:
        videos = _vidrouter(tar)

    assert [v.findtext("youtubeid") for v in videos] == ["dQw4w9WgXcQ"]


def test_edx_hosted_video_has_no_youtubeid(tmp_path):
    video = VideoComponent(
        "vid1", "Video 1", youtube_id=None, html5_sources=["https://edx-video.net/abc.m3u8", ""]
    )
    with _build(tmp_path, [_page("<p>intro</p>"), video]) as tar:
        videos = _vidrouter(tar)

    assert [v.findtext("youtubeid") for v in videos] == [""]


def test_legacy_youtube_attr_reaches_vidrouter_block(tmp_path):
    video = VideoComponent("vid1", "Video 1", youtube_id="_tX7iFAJvZY", legacy_youtube_attr=True)
    with _build(tmp_path, [_page("<p>intro</p>"), video]) as tar:
        videos = _vidrouter(tar)

    assert [v.findtext("youtubeid") for v in videos] == ["_tX7iFAJvZY"]


def test_edx_video_id_without_youtube_keys_the_video(tmp_path):
    video = VideoComponent("vid1", "Video 1", youtube_id=None, edx_video_id="d54b76a4-c214-49ea-a4da-161e7f8520a3")
    with _build(tmp_path, [_page("<p>intro</p>"), video]) as tar:
        videos = _vidrouter(tar)
        pages = _pages(tar)

    assert videos[0].findtext("vidkey") == "d54b76a4-c214-49ea-a4da-161e7f8520a3"
    assert videos[0].findtext("edxvideoid") == "d54b76a4-c214-49ea-a4da-161e7f8520a3"
    assert videos[0].findtext("youtubeid") == ""
    assert "[[vid:d54b76a4-c214-49ea-a4da-161e7f8520a3]]" in pages


# older download widget cases


def test_dframe_data_attrs_reach_tool_page(tmp_path):
    server = _ToolServer(tmp_path)
    content = (
        f'<iframe class="dframe" data-downloadid="{_ID}" data-lang="nl" '
        'data-filetype="webm" data-ccSA="n" data-ccNC="n"></iframe>'
    )
    with _build(tmp_path, [_page(content)], server) as tar:
        pages = _pages(tar)

    assert "lang=nl&ft=webm&ccSA=n&ccNC=n" in server.text_calls[0]
    assert "video-download" in pages


def test_dframe_without_slide_deck_has_no_other_tab(tmp_path):
    with _build(tmp_path, [_page(f'<iframe class="dframe" data-downloadid="{_ID}"></iframe>')],
                _ToolServer(tmp_path, slides=False)) as tar:
        pages = _pages(tar)

    assert "video-download" in pages
    assert "other-download" not in pages
    assert "slides.pdf" not in pages


def test_dframe_kept_when_tool_page_unavailable(tmp_path):
    with _build(tmp_path, [_page(f'<iframe class="dframe" data-downloadid="{_ID}"></iframe>')],
                _ToolServer(tmp_path, up=False)) as tar:
        pages = _pages(tar)

    assert 'class="dframe"' in pages
    assert "TUD_box_download" not in pages


def test_dframe_kept_without_fetcher(tmp_path):
    with _build(tmp_path, [_page(f'<iframe class="dframe" data-downloadid="{_ID}"></iframe>')]) as tar:
        pages = _pages(tar)

    assert 'class="dframe"' in pages


def test_single_dframe_and_video_pair_download_id(tmp_path):
    components = [
        _page(f'<iframe class="dframe" data-downloadid="{_ID}"></iframe>'),
        VideoComponent("vid1", "Video 1"),
    ]
    with _build(tmp_path, components, _ToolServer(tmp_path)) as tar:
        videos = _vidrouter(tar)

    assert [v.findtext("tuddownloadid") for v in videos] == [_ID]


def test_ambiguous_dframes_inline_both_and_pair_none(tmp_path):
    components = [
        _page('<iframe class="dframe" data-downloadid="a"></iframe><iframe class="dframe" data-downloadid="b"></iframe>'),
        VideoComponent("vid1", "Video 1"),
        VideoComponent("vid2", "Video 2", youtube_id="_tX7iFAJvZY"),
    ]
    with _build(tmp_path, components, _ToolServer(tmp_path, known=("a", "b"))) as tar:
        pages = _pages(tar)
        videos = _vidrouter(tar)

    assert pages.count('class="TUD_box_download"') == 2
    assert "Sorry, there don" not in pages
    assert [v.findtext("tuddownloadid") for v in videos] == ["", ""]
