from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

from ocw.parser import download_tool
from tests.download_tool_pages import tool_page_html


def _path(url: str) -> str:
    return parse_qs(urlparse(url).query)["path"][0]


def test_tool_url_plain_id_is_encoded_once():
    assert _path(download_tool.tool_url("Week 1/Lecture 1", "edx")) == "Week 1/Lecture 1"


def test_tool_url_already_encoded_id_is_not_encoded_again():
    url = download_tool.tool_url("Week%201/Lecture%201", "edx")
    assert "%2520" not in url
    assert _path(url) == "Week 1/Lecture 1"


def test_tool_url_same_for_plain_and_encoded_id():
    assert download_tool.tool_url("Week%201/L%201", "edx") == download_tool.tool_url("Week 1/L 1", "edx")


def _pages(url: str) -> BeautifulSoup:
    return BeautifulSoup(tool_page_html(_path(url)), "html.parser")


def test_replace_dframes_inlines_each_frame_and_returns_ids():
    root = BeautifulSoup(
        '<div><iframe class="dframe" data-downloadid="a"></iframe>'
        '<iframe class="dframe" data-downloadid="b" data-lang="nl"></iframe></div>',
        "html.parser",
    )
    calls: list[str] = []

    def fetch(url: str) -> BeautifulSoup:
        calls.append(url)
        return _pages(url)

    ids = download_tool.replace_dframes(root, "edx", fetch, lambda url: None)

    assert ids == ["a", "b"]
    assert not root.select("iframe.dframe")
    assert len(root.select("div.TUD_box_download")) == 2
    assert "lang=nl" in calls[1]


def test_replace_dframes_keeps_frame_when_page_unavailable():
    root = BeautifulSoup('<iframe class="dframe" data-downloadid="a"></iframe>', "html.parser")

    ids = download_tool.replace_dframes(root, "edx", lambda url: None, lambda url: None)

    assert ids == []
    assert root.select("iframe.dframe")


def test_replace_dframes_drops_frame_without_id():
    """Calc001x has a dframe with `data-downloadid=""`; asking the tool for it only gives the "no downloads" page."""
    root = BeautifulSoup('<div><iframe class="dframe" data-downloadid=""></iframe></div>', "html.parser")
    calls: list[str] = []

    def fetch(url: str) -> BeautifulSoup:
        calls.append(url)
        return _pages(url)

    ids = download_tool.replace_dframes(root, "edx", fetch, lambda url: None)

    assert ids == []
    assert calls == []
    assert not root.select("iframe.dframe, div.TUD_box_download")
