from pathlib import Path

import pytest

from ocw.utils import (
    _Counter,
    _EDX_HOST_RE,
    esc,
    resolve_asset_name,
    rewrite_static_urls,
    sha1_of,
    warn_external_edx_urls,
    warn_external_wp_urls,
)


def test_esc_encodes_html_special_chars():
    assert esc('a & <b> "c"') == "a &amp; &lt;b&gt; &quot;c&quot;"


def test_esc_returns_empty_string_for_none():
    assert esc(None) == ""


def test_esc_strips_illegal_xml_control_chars():
    assert esc("veri\x0ccation") == "verication"
    assert esc("a\x00b\x1fc") == "abc"


def test_esc_keeps_legal_whitespace():
    assert esc("a\tb\nc\rd") == "a\tb\nc\rd"


def test_rewrite_static_urls_replaces_static_prefix():
    assert (
        rewrite_static_urls('<img src="/static/x.png"/>')
        == '<img src="@@PLUGINFILE@@/x.png"/>'
    )


def test_rewrite_static_urls_no_change_when_no_match():
    assert rewrite_static_urls("<p>hello</p>") == "<p>hello</p>"


_COURSEWARE = (
    "/assets/courseware/v1/bc8a0f4b08f365edd9b2e67d21563c7e/"
    "asset-v1:DelftX+SE1x+3T2022+type@asset+block/Thierry_de_Vrijer.jpg"
)


def test_rewrite_static_urls_bundles_courseware_link_when_file_is_local():
    html = f'<img src="{_COURSEWARE}"/>'
    static = {"Thierry_de_Vrijer.jpg": Path("x")}
    assert rewrite_static_urls(html, static) == '<img src="@@PLUGINFILE@@/Thierry_de_Vrijer.jpg"/>'


def test_rewrite_static_urls_leaves_courseware_link_when_file_is_missing():
    html = f'<img src="{_COURSEWARE}"/>'
    assert rewrite_static_urls(html, {"other.png": Path("x")}) == html


def test_rewrite_static_urls_bundles_absolute_courseware_link():
    html = f'<img src="https://courses.edx.org{_COURSEWARE}"/>'
    static = {"Thierry_de_Vrijer.jpg": Path("x")}
    assert rewrite_static_urls(html, static) == '<img src="@@PLUGINFILE@@/Thierry_de_Vrijer.jpg"/>'


@pytest.mark.parametrize(
    "url",
    [
        _COURSEWARE,
        f"https://courses.edx.org{_COURSEWARE}",
        "/asset-v1:DelftX+SE1x+3T2022+type@asset+block@Thierry_de_Vrijer.jpg",
        "/static/Thierry_de_Vrijer.jpg",
    ],
)
def test_resolve_asset_name_courseware_and_existing_forms(url):
    assert resolve_asset_name(url) == "Thierry_de_Vrijer.jpg"


def test_sha1_of_returns_40char_hex(tmp_path):
    f = tmp_path / "f.txt"
    f.write_bytes(b"hello")
    assert len(sha1_of(f)) == 40


def test_counter_increments_from_start():
    c = _Counter(start=5)
    assert c.next() == 5
    assert c.next() == 6


def test_warn_external_edx_urls_logs_on_edx_host(caplog):
    with caplog.at_level("WARNING", logger="ocw.converter"):
        warn_external_edx_urls('<img src="https://courses.edx.org/asset-v1:x.png"/>')
    assert "still hosted on edX" in caplog.text


@pytest.mark.parametrize(
    "url",
    [
        "https://prod-edxapp.edx-cdn.org/assets/x.png",
        "https://edxapp.org/x.png",
        "https://edx.readthedocs.io/en/latest/",
    ],
)
def test_warn_external_edx_urls_logs_on_edx_asset_hosts(caplog, url):
    with caplog.at_level("WARNING", logger="ocw.converter"):
        warn_external_edx_urls(f'<img src="{url}"/>')
    assert "still hosted on edX" in caplog.text


def test_warn_external_edx_urls_logs_on_protocol_relative_url(caplog):
    with caplog.at_level("WARNING", logger="ocw.converter"):
        warn_external_edx_urls('<img src="//prod-edxapp.edx-cdn.org/assets/x.png"/>')
    assert "still hosted on edX" in caplog.text


def test_warn_external_wp_urls_logs_on_protocol_relative_url(caplog):
    with caplog.at_level("WARNING", logger="ocw.converter"):
        warn_external_wp_urls('<img src="//ocw.tudelft.nl/wp-content/uploads/x.png"/>')
    assert "still hosted on ocw.tudelft.nl" in caplog.text


def test_warn_external_edx_urls_silent_on_www_edx_org():
    """www.edx.org is deliberately excluded — generic marketing/FAQ links,
    not asset dependencies (plan_2.md "Survey findings")."""
    assert _EDX_HOST_RE.findall('<a href="https://www.edx.org/about">') == []


def test_warn_external_edx_urls_silent_on_local_content(caplog):
    with caplog.at_level("WARNING", logger="ocw.converter"):
        warn_external_edx_urls('<img src="@@PLUGINFILE@@/x.png"/>')
    assert caplog.text == ""
