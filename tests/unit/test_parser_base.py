import pytest

from ocw.parser import base


@pytest.mark.parametrize(
    "url",
    [
        "https://youtu.be/dQw4w9WgXcQ",
        " https://youtu.be/dQw4w9WgXcQ ",
        "https://www.youtube.com/embed/dQw4w9WgXcQ",
        "https://www.youtube.com/embed/dQw4w9WgXcQ?rel=0",
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=1",
        "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
    ],
)
def test_youtube_id_from_any_link_form(url):
    assert base.youtube_id(url) == "dQw4w9WgXcQ"


@pytest.mark.parametrize("url", ["", "https://edx-video.net/abc.m3u8", "https://collegerama.tudelft.nl/x"])
def test_youtube_id_none_for_non_youtube(url):
    assert base.youtube_id(url) is None


def test_video_record_shape():
    record = base.video_record(
        "Lecture 1",
        "lec 1",
        "lec1",
        "Ch > Seq > Lecture 1",
        youtubeid="dQw4w9WgXcQ",
        edxvideoid="evid",
    )

    assert record == {
        "type": "video",
        "display_name": "Lecture 1",
        "vidkey": "lec_1",
        "youtubeid": "dQw4w9WgXcQ",
        "edxvideoid": "evid",
        "srtbaseid": "evid",
        "tuddownloadid": None,
        "collegeramaid": None,
        "urlname": "lec1",
        "videopagepath": "Ch > Seq > Lecture 1",
    }
