"""Offline media faults using short, temporary ffmpeg-generated test recordings."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from quran_vocab.media.validated import (
    AudioValidationError, FetchResult, MediaCache, validate_audio,
)

URL = "https://audio.qurancdn.com/wbw/001_001_001.mp3"
OTHER_URL = "https://audio.qurancdn.com/wbw/001_001_002.mp3"


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg and ffprobe required")
class ValidatedMediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.fixtures.cleanup)
        cls.audio = []
        for frequency in (440, 660):
            path = Path(cls.fixtures.name) / f"synthetic-{frequency}.mp3"
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                f"sine=frequency={frequency}:duration=0.3", "-c:a", "libmp3lame", "-q:a", "5", str(path),
            ], capture_output=True, check=True)
            cls.audio.append(path)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name) / "new-cache"

    def fetcher(self, body=None, content_type="audio/mpeg", status=200):
        body = self.audio[0].read_bytes() if body is None else body
        return lambda url: FetchResult(status, content_type, body)

    def test_constructor_and_missing_offline_lookup_have_no_io_or_network(self):
        def forbidden(url):
            self.fail("offline lookup invoked fetch")
        cache = MediaCache(self.directory, fetch=forbidden)
        self.assertFalse(self.directory.exists())
        self.assertEqual(cache.resolve(URL)["status"], "missing")
        self.assertFalse(self.directory.exists())
        self.assertEqual(cache.resolve(URL, refresh=True)["reason"], "refresh_requires_download")
        self.assertEqual(MediaCache(self.directory).resolve(URL, allow_download=True)["reason"], "no_explicit_fetcher")

    def test_full_decode_and_declared_length_metadata(self):
        metadata = validate_audio(self.audio[0])
        self.assertEqual(metadata["sha256"], hashlib.sha256(self.audio[0].read_bytes()).hexdigest())
        self.assertEqual(metadata["bytes"], self.audio[0].stat().st_size)
        self.assertEqual(metadata["codec"], "mp3")
        self.assertGreater(metadata["decoded_frames"], 0)
        self.assertGreater(metadata["duration"], 0)
        self.assertEqual(metadata["length_check"], "declared-length")

    def test_html_empty_wav_and_partial_or_whole_frame_truncation_rejected(self):
        raw = self.audio[0].read_bytes()
        packets = json.loads(subprocess.run([
            "ffprobe", "-v", "error", "-show_entries", "packet=pos", "-of", "json", str(self.audio[0]),
        ], capture_output=True, check=True).stdout)["packets"]
        final_frame_offset = int(packets[-1]["pos"])
        bodies = (b"", b"<html>HTTP 200 is not MP3</html>", b"RIFF" + b"\x00" * 100,
                  raw[:-5], raw[:final_frame_offset])
        for number, body in enumerate(bodies):
            with self.subTest(number=number):
                path = Path(self.temp.name) / f"fault-{number}.mp3"
                path.write_bytes(body)
                with self.assertRaises(AudioValidationError):
                    validate_audio(path)

    def test_decoder_absence_fails_closed(self):
        with patch("quran_vocab.media.validated.subprocess.run", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(AudioValidationError, "decoder_unavailable"):
                validate_audio(self.audio[0])

    def test_unindexed_audio_reports_its_completeness_limit(self):
        path = Path(self.temp.name) / "unindexed.mp3"
        subprocess.run([
            "ffmpeg", "-v", "error", "-i", str(self.audio[0]), "-c:a", "copy",
            "-write_xing", "0", str(path),
        ], capture_output=True, check=True)
        metadata = validate_audio(path)
        self.assertEqual(metadata["length_check"], "frame-boundaries-only")
        self.assertIsNone(metadata["declared_bytes"])

    def test_status_mime_and_body_size_fail_without_index_publication(self):
        cases = [
            (self.fetcher(status=404), "fetch_failed"),
            (self.fetcher(content_type="text/html"), "invalid_audio"),
            (self.fetcher(body=b"<html>pretend mp3</html>"), "invalid_audio"),
            (self.fetcher(body=b""), "invalid_audio"),
        ]
        for fetch, expected in cases:
            result = MediaCache(self.directory, fetch=fetch).resolve(URL, allow_download=True)
            self.assertEqual(result["status"], expected)
            self.assertFalse((self.directory / "index.json").exists())
        result = MediaCache(self.directory, fetch=self.fetcher(), max_bytes=20).resolve(URL, allow_download=True)
        self.assertEqual(result["status"], "invalid_audio")
        self.assertFalse((self.directory / "index.json").exists())

    def test_adopt_preserves_source_and_cross_url_content_deduplicates(self):
        before = self.audio[0].read_bytes()
        cache = MediaCache(self.directory)
        first = cache.adopt(URL, self.audio[0])
        second = cache.adopt(OTHER_URL, self.audio[0])
        self.assertEqual(first["status"], "ready")
        self.assertEqual(first["path"], second["path"])
        self.assertEqual(first["path"].name, f"{first['sha256']}.mp3")
        self.assertEqual(self.audio[0].read_bytes(), before)
        self.assertEqual(len(list(self.directory.glob("*.mp3"))), 1)
        self.assertEqual(cache.resolve(URL)["source"], "cache")
        index = json.loads((self.directory / "index.json").read_text())
        self.assertEqual(index["revision"], 2)
        self.assertFalse(list(self.directory.glob(".audio-*")))
        self.assertFalse((self.directory / ".media-cache.lock").exists())

    def test_refresh_is_explicit_and_new_content_uses_new_filename(self):
        calls = []
        def fetch(url):
            calls.append(url)
            return FetchResult(200, "audio/mpeg; charset=binary", self.audio[len(calls) - 1].read_bytes())
        cache = MediaCache(self.directory, fetch=fetch)
        old = cache.resolve(URL, allow_download=True)
        self.assertEqual(cache.resolve(URL, allow_download=True)["sha256"], old["sha256"])
        self.assertEqual(len(calls), 1)
        new = cache.resolve(URL, allow_download=True, refresh=True)
        self.assertEqual(new["status"], "ready")
        self.assertNotEqual(old["path"], new["path"])
        self.assertTrue(old["path"].exists())
        self.assertEqual(cache.resolve(URL)["sha256"], new["sha256"])

    def test_corrupt_content_or_metadata_is_preserved_and_rejected_offline(self):
        cache = MediaCache(self.directory)
        ready = cache.adopt(URL, self.audio[0])
        poisoned = self.audio[1].read_bytes()
        ready["path"].write_bytes(poisoned)
        result = cache.resolve(URL)
        self.assertEqual(result["status"], "invalid_cache")
        self.assertEqual(ready["path"].read_bytes(), poisoned)
        # A corrupt object cannot be silently overwritten even by explicit adoption.
        rejected = cache.adopt(URL, self.audio[0], refresh=True)
        self.assertEqual(rejected["status"], "conflict")
        self.assertEqual(ready["path"].read_bytes(), poisoned)
        self.assertFalse((self.directory / ".media-cache.lock").exists())

    def test_path_traversal_and_foreign_or_credentialed_urls_rejected(self):
        cache = MediaCache(self.directory, fetch=lambda url: self.fail("unsafe fetch"))
        for url in [
            "http://audio.qurancdn.com/wbw/a.mp3", "https://elsewhere.test/wbw/a.mp3",
            "https://user:password@audio.qurancdn.com/wbw/a.mp3",
            "https://audio.qurancdn.com:443/wbw/a.mp3",
            "https://audio.qurancdn.com/wbw/../secret", "https://audio.qurancdn.com/%252e%252e/secret",
            "https://audio.qurancdn.com/wbw/a.mp3?token=secret", "https://audio.qurancdn.com/wbw/%5csecret",
        ]:
            with self.subTest(url=url):
                self.assertEqual(cache.resolve(url, allow_download=True)["status"], "blocked")
        self.assertFalse(self.directory.exists())

    def test_index_object_paths_cannot_escape_cache(self):
        cache = MediaCache(self.directory)
        cache.adopt(URL, self.audio[0])
        index_path = self.directory / "index.json"
        index = json.loads(index_path.read_text())
        index["entries"][URL]["filename"] = "../../elsewhere.mp3"
        index_path.write_text(json.dumps(index))
        self.assertEqual(cache.resolve(URL)["reason"], "invalid_object_reference")

    def test_tampered_validation_metadata_is_rejected_without_rewriting_index(self):
        cache = MediaCache(self.directory)
        cache.adopt(URL, self.audio[0])
        path = self.directory / "index.json"
        index = json.loads(path.read_text())
        index["entries"][URL]["duration"] += 1
        raw = json.dumps(index)
        path.write_text(raw)
        self.assertEqual(cache.resolve(URL)["status"], "invalid_cache")
        self.assertEqual(path.read_text(), raw)

    def test_existing_lock_and_stale_fetch_fail_without_lost_update(self):
        cache = MediaCache(self.directory, fetch=self.fetcher())
        self.directory.mkdir()
        lock = self.directory / ".media-cache.lock"
        lock.write_text("someone-elses-lock")
        self.assertEqual(cache.resolve(URL, allow_download=True)["status"], "conflict")
        self.assertEqual(lock.read_text(), "someone-elses-lock")
        lock.unlink()
        def competing_fetch(url):
            other = MediaCache(self.directory).adopt(OTHER_URL, self.audio[1])
            self.assertEqual(other["status"], "ready")
            return FetchResult(200, "audio/mpeg", self.audio[0].read_bytes())
        result = MediaCache(self.directory, fetch=competing_fetch).resolve(URL, allow_download=True)
        self.assertEqual(result["reason"], "cache_changed_during_fetch")
        self.assertEqual(cache.resolve(URL)["status"], "missing")
        self.assertEqual(cache.resolve(OTHER_URL)["status"], "ready")

    def test_failed_index_write_leaves_no_false_ready_or_partial_file(self):
        cache = MediaCache(self.directory, fetch=self.fetcher())
        with patch.object(cache, "_write_index", side_effect=OSError("simulated interruption")):
            self.assertEqual(cache.resolve(URL, allow_download=True)["status"], "cache_error")
        self.assertFalse((self.directory / "index.json").exists())
        self.assertFalse((self.directory / ".media-cache.lock").exists())
        self.assertFalse(list(self.directory.glob(".audio-*")))
        self.assertEqual(cache.resolve(URL)["status"], "missing")
        # Immutable orphan is safe to reuse on retry; only the index publishes readiness.
        self.assertEqual(cache.resolve(URL, allow_download=True)["status"], "ready")


if __name__ == "__main__":
    unittest.main()
