import sys
import types

import pytest

from tone_matcher.pipeline.youtube_downloader import download_audio, validate_youtube_url


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=abc123",
        "https://youtu.be/abc123",
        "https://m.youtube.com/watch?v=abc123",
    ],
)
def test_validate_youtube_url_accepts_known_hosts(url):
    assert validate_youtube_url(url) == url


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.com/watch?v=abc123",
        "ftp://youtube.com/watch?v=abc123",
        "file:///etc/passwd",
        "javascript:alert(1)",
    ],
)
def test_validate_youtube_url_rejects_untrusted_input(url):
    with pytest.raises(ValueError):
        validate_youtube_url(url)


def test_download_audio_rejects_invalid_url_before_touching_yt_dlp(tmp_path):
    with pytest.raises(ValueError):
        download_audio("https://evil.com/x", tmp_path)


def test_download_audio_uses_yt_dlp_and_returns_downloaded_path(tmp_path, monkeypatch):
    expected_path = tmp_path / "abc123.m4a"

    class FakeYoutubeDL:
        def __init__(self, opts):
            self.opts = opts

        def __enter__(self):
            return self

        def __exit__(self, *exc_info):
            return False

        def extract_info(self, url, download):
            assert download is True
            return {"id": "abc123", "ext": "m4a"}

        def prepare_filename(self, info):
            return str(expected_path)

    fake_module = types.SimpleNamespace(YoutubeDL=FakeYoutubeDL)
    monkeypatch.setitem(sys.modules, "yt_dlp", fake_module)

    result = download_audio("https://youtu.be/abc123", tmp_path)

    assert result == expected_path
    assert tmp_path.is_dir()
