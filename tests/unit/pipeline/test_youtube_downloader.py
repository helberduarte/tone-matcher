import sys
import types

import pytest

from tone_matcher.pipeline.youtube_downloader import _parse_timestamp, download_audio, validate_youtube_url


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


# ---------- recorte de tempo (--start/--end) ----------


@pytest.mark.parametrize(
    ("value", "expected_seconds"),
    [
        (42, 42.0),
        (42.5, 42.5),
        ("42", 42.0),
        ("01:15", 75.0),
        ("02:33", 153.0),
        ("1:02:03", 3723.0),
    ],
)
def test_parse_timestamp_accepts_seconds_and_mm_ss(value, expected_seconds):
    assert _parse_timestamp(value) == expected_seconds


@pytest.mark.parametrize("value", ["abc", "1:2:3:4", ""])
def test_parse_timestamp_rejects_malformed_input(value):
    with pytest.raises(ValueError):
        _parse_timestamp(value)


def test_download_audio_requires_both_start_and_end_together(tmp_path):
    with pytest.raises(ValueError):
        download_audio("https://youtu.be/abc123", tmp_path, start="01:15")

    with pytest.raises(ValueError):
        download_audio("https://youtu.be/abc123", tmp_path, end="02:33")


def test_download_audio_rejects_end_before_start(tmp_path):
    with pytest.raises(ValueError):
        download_audio("https://youtu.be/abc123", tmp_path, start="02:33", end="01:15")


def test_download_audio_passes_time_range_to_yt_dlp(tmp_path, monkeypatch):
    captured_opts = {}

    class FakeYoutubeDL:
        def __init__(self, opts):
            captured_opts.update(opts)

        def __enter__(self):
            return self

        def __exit__(self, *exc_info):
            return False

        def extract_info(self, url, download):
            return {"id": "abc123", "ext": "m4a"}

        def prepare_filename(self, info):
            return str(tmp_path / "abc123.m4a")

    class FakeDownloadRangeFunc:
        def __init__(self, chapters, ranges):
            self.chapters = chapters
            self.ranges = ranges

    fake_yt_dlp = types.SimpleNamespace(YoutubeDL=FakeYoutubeDL)
    fake_utils = types.SimpleNamespace(download_range_func=FakeDownloadRangeFunc)
    monkeypatch.setitem(sys.modules, "yt_dlp", fake_yt_dlp)
    monkeypatch.setitem(sys.modules, "yt_dlp.utils", fake_utils)

    download_audio("https://youtu.be/abc123", tmp_path, start="01:15", end="02:33")

    assert captured_opts["download_ranges"].ranges == [(75.0, 153.0)]
    assert captured_opts["force_keyframes_at_cuts"] is True


def test_download_audio_without_range_does_not_set_download_ranges(tmp_path, monkeypatch):
    captured_opts = {}

    class FakeYoutubeDL:
        def __init__(self, opts):
            captured_opts.update(opts)

        def __enter__(self):
            return self

        def __exit__(self, *exc_info):
            return False

        def extract_info(self, url, download):
            return {"id": "abc123", "ext": "m4a"}

        def prepare_filename(self, info):
            return str(tmp_path / "abc123.m4a")

    monkeypatch.setitem(sys.modules, "yt_dlp", types.SimpleNamespace(YoutubeDL=FakeYoutubeDL))

    download_audio("https://youtu.be/abc123", tmp_path)

    assert "download_ranges" not in captured_opts
