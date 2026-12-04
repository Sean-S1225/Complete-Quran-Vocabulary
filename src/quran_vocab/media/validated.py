"""Explicit MP3 validation and content-addressed cache; no default network client.

Validation proves decodability and byte identity, not the spoken word or rights.
Complete frame boundaries and available Xing/VBRI length claims are checked.
An unindexed stream truncated exactly at a frame boundary cannot be identified
as incomplete without an independently trusted expected length/hash.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from typing import Callable
from urllib.parse import unquote, urlsplit
import uuid

SCHEMA = "quran-vocab.media-cache.v1"
VALIDATION_VERSION = "mp3-frames-decode-v1"
DEFAULT_MAX_BYTES = 32 * 1024 * 1024


class AudioValidationError(ValueError):
    """Bytes are not a structurally complete, decodable MPEG Layer III stream."""


@dataclass(frozen=True)
class FetchResult:
    status_code: int
    content_type: str
    body: bytes


def _frame_structure(data: bytes) -> dict:
    start, end = 0, len(data)
    if data[:3] == b"ID3":
        if len(data) < 10 or data[3] not in (2, 3, 4) or any(b & 0x80 for b in data[6:10]):
            raise AudioValidationError("invalid_id3_header")
        size = sum(b << shift for b, shift in zip(data[6:10], (21, 14, 7, 0)))
        start = 10 + size + (10 if data[3] == 4 and data[5] & 0x10 else 0)
        if start > end:
            raise AudioValidationError("truncated_id3_tag")
    if end - start >= 128 and data[end - 128:end - 125] == b"TAG":
        end -= 128
    # APEv2 footer: its size includes footer/items, excluding an optional header.
    if end - start >= 32 and data[end - 32:end - 24] == b"APETAGEX":
        size = struct.unpack_from("<I", data, end - 20)[0]
        if size < 32 or size > end - start:
            raise AudioValidationError("invalid_ape_tag")
        end -= size
        if end - start >= 32 and data[end - 32:end - 24] == b"APETAGEX":
            end -= 32
    offset, frames, sample_rate = start, 0, None
    declared_frames = declared_bytes = None
    while offset < end:
        if end - offset < 4:
            raise AudioValidationError("truncated_mpeg_header")
        header = int.from_bytes(data[offset:offset + 4], "big")
        version = (header >> 19) & 3
        layer = (header >> 17) & 3
        bitrate_index, rate_index = (header >> 12) & 15, (header >> 10) & 3
        if (header >> 21 != 0x7FF or version == 1 or layer != 1
                or bitrate_index in (0, 15) or rate_index == 3):
            raise AudioValidationError("invalid_mpeg_layer3_frame")
        rates = (44100, 48000, 32000)
        rate = rates[rate_index] // (1 if version == 3 else 2 if version == 2 else 4)
        if sample_rate is not None and sample_rate != rate:
            raise AudioValidationError("inconsistent_sample_rate")
        sample_rate = rate
        bitrates = ((32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320)
                    if version == 3 else (8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160))
        frame_size = ((144000 if version == 3 else 72000) * bitrates[bitrate_index - 1] // rate
                      + ((header >> 9) & 1))
        if offset + frame_size > end:
            raise AudioValidationError("truncated_mpeg_frame")
        if frames == 0:
            mono = ((header >> 6) & 3) == 3
            side_info = (17 if mono else 32) if version == 3 else (9 if mono else 17)
            tag = offset + 4 + (0 if header & (1 << 16) else 2) + side_info
            if data[tag:tag + 4] in (b"Xing", b"Info"):
                if tag + 8 > offset + frame_size:
                    raise AudioValidationError("truncated_xing_header")
                flags = int.from_bytes(data[tag + 4:tag + 8], "big")
                cursor = tag + 8
                if flags & 1:
                    declared_frames = int.from_bytes(data[cursor:cursor + 4], "big")
                    cursor += 4
                if flags & 2:
                    declared_bytes = int.from_bytes(data[cursor:cursor + 4], "big")
                    cursor += 4
                if cursor > offset + frame_size:
                    raise AudioValidationError("truncated_xing_counts")
            vbri = offset + 4 + 32
            if data[vbri:vbri + 4] == b"VBRI":
                if vbri + 18 > offset + frame_size:
                    raise AudioValidationError("truncated_vbri_counts")
                declared_bytes = int.from_bytes(data[vbri + 10:vbri + 14], "big")
                declared_frames = int.from_bytes(data[vbri + 14:vbri + 18], "big")
        offset += frame_size
        frames += 1
    if frames < 2:
        raise AudioValidationError("insufficient_mpeg_frames")
    if declared_frames is not None and declared_frames not in (frames, frames - 1):
        raise AudioValidationError("declared_frame_count_mismatch")
    if declared_bytes is not None and declared_bytes != end - start:
        raise AudioValidationError("declared_byte_count_mismatch")
    return {
        "mpeg_frames": frames, "declared_frames": declared_frames,
        "declared_bytes": declared_bytes,
        "length_check": "declared-length" if declared_bytes is not None else "frame-boundaries-only",
    }


def _tool(command: list[str], timeout: float) -> subprocess.CompletedProcess:
    try:
        result = subprocess.run(command, capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AudioValidationError(f"decoder_unavailable_or_timeout:{type(exc).__name__}") from exc
    if result.returncode or result.stderr.strip():
        raise AudioValidationError("decoder_rejected_audio:" + result.stderr.decode("utf-8", "replace")[:240])
    return result


def _read_bounded(path: Path, max_bytes: int) -> bytes:
    if not path.is_file() or path.is_symlink():
        raise AudioValidationError("not_a_regular_audio_file")
    with path.open("rb") as source:
        data = source.read(max_bytes + 1)
    if not data:
        raise AudioValidationError("empty_audio")
    if len(data) > max_bytes:
        raise AudioValidationError("audio_exceeds_byte_limit")
    return data


def validate_audio(path, *, max_bytes=DEFAULT_MAX_BYTES, timeout=30) -> dict:
    """Read/fully decode an MP3, returning verified content metadata; never write.

    ffprobe and ffmpeg must be installed. Truncated frames and available declared
    lengths are checked in addition to strict decoder errors. No audible identity,
    source completeness or listening acceptance is inferred.
    """
    path = Path(path)
    data = _read_bounded(path, max_bytes)
    frames = _frame_structure(data)
    probe = _tool([
        "ffprobe", "-v", "error", "-count_frames", "-show_entries",
        "stream=codec_name,sample_rate,channels,nb_read_frames:format=format_name,duration",
        "-of", "json", str(path.resolve()),
    ], timeout)
    try:
        info = json.loads(probe.stdout)
        streams = info["streams"]
        stream = streams[0]
        duration = float(info["format"]["duration"])
        decoded_frames = int(stream["nb_read_frames"])
        sample_rate, channels = int(stream["sample_rate"]), int(stream["channels"])
        valid = (len(streams) == 1 and stream["codec_name"] == "mp3"
                 and info["format"]["format_name"] == "mp3" and decoded_frames > 0
                 and math.isfinite(duration) and duration > 0 and sample_rate > 0 and channels in (1, 2))
    except (KeyError, TypeError, ValueError, IndexError, json.JSONDecodeError) as exc:
        raise AudioValidationError("invalid_probe_metadata") from exc
    if not valid:
        raise AudioValidationError("unsupported_or_empty_audio_stream")
    _tool([
        "ffmpeg", "-v", "error", "-xerror", "-err_detect", "explode", "-i",
        str(path.resolve()), "-map", "0:a:0", "-f", "null", "-",
    ], timeout)
    if _read_bounded(path, max_bytes) != data:
        raise AudioValidationError("audio_changed_during_validation")
    return {
        "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
        "duration": duration, "codec": "mp3", "sample_rate": sample_rate,
        "channels": channels, "decoded_frames": decoded_frames,
        "validation_version": VALIDATION_VERSION, **frames,
    }


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_index_key")
        result[key] = value
    return result


class _CacheConflict(ValueError):
    pass


class MediaCache:
    """A cache with immutable SHA256 objects and an atomically replaced URL index.

    No constructor IO. resolve never fetches unless allow_download=True and a
    caller-supplied bounded fetch callable exists. Offline reads never repair or
    delete corrupt content. adopt is an explicit validated copy, preserving its
    source file. Concurrent/stale writers fail closed; locks are never stolen.
    """

    def __init__(self, directory, fetch: Callable[[str], FetchResult] | None = None,
                 *, allowed_hosts=("audio.qurancdn.com",), max_bytes=DEFAULT_MAX_BYTES, timeout=30):
        self.directory = Path(directory)
        self.fetch = fetch
        self.allowed_hosts = frozenset(host.lower() for host in allowed_hosts)
        self.max_bytes, self.timeout = max_bytes, timeout
        if not self.allowed_hosts or max_bytes <= 0 or timeout <= 0:
            raise ValueError("invalid_cache_configuration")

    def _url(self, url):
        if not isinstance(url, str) or any(ord(char) < 33 for char in url):
            raise ValueError("invalid_media_url")
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.hostname not in self.allowed_hosts
                or parsed.username is not None or parsed.password is not None
                or parsed.port is not None or parsed.query or parsed.fragment):
            raise ValueError("unapproved_media_url")
        decoded = parsed.path
        for _ in range(3):
            decoded = unquote(decoded)
        if (not decoded.startswith("/") or decoded == "/" or "\\" in decoded
                or "%" in decoded
                or any(ord(char) < 32 for char in decoded)
                or any(part in ("", ".", "..") for part in decoded[1:].split("/"))):
            raise ValueError("unsafe_media_path")
        return f"https://{parsed.hostname}{parsed.path}"

    def _index(self):
        path = self.directory / "index.json"
        if not path.exists():
            return {"schema": SCHEMA, "revision": 0, "entries": {}}, None
        if path.is_symlink() or path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("invalid_cache_index")
        raw = path.read_bytes()
        value = json.loads(raw, object_pairs_hook=_unique_object)
        if (not isinstance(value, dict) or value.get("schema") != SCHEMA
                or type(value.get("revision")) is not int or value["revision"] < 0
                or not isinstance(value.get("entries"), dict)):
            raise ValueError("invalid_cache_index")
        return value, hashlib.sha256(raw).hexdigest()

    def _cached(self, url, index):
        entry = index["entries"].get(url)
        if entry is None:
            return {"status": "missing", "url": url}
        digest = entry.get("sha256") if isinstance(entry, dict) else None
        if (not isinstance(digest, str) or len(digest) != 64
                or any(c not in "0123456789abcdef" for c in digest)
                or entry.get("filename") != f"{digest}.mp3"):
            return {"status": "invalid_cache", "url": url, "reason": "invalid_object_reference"}
        path = self.directory / entry["filename"]
        try:
            metadata = validate_audio(path, max_bytes=self.max_bytes, timeout=self.timeout)
            if metadata != {key: entry.get(key) for key in metadata} or metadata["sha256"] != digest:
                raise AudioValidationError("cache_metadata_or_hash_mismatch")
        except (OSError, AudioValidationError) as exc:
            return {"status": "invalid_cache", "url": url, "reason": str(exc)}
        return {"status": "ready", "url": url, "path": path, "cache_revision": index["revision"],
                "source": "cache", **metadata}

    def resolve(self, url, *, allow_download=False, refresh=False):
        """Return ready/missing/failure metadata; failures never imply acceptance."""
        try:
            url = self._url(url)
        except ValueError as exc:
            return {"status": "blocked", "url": "[rejected media URL]", "reason": str(exc)}
        try:
            index, fingerprint = self._index()
        except (OSError, ValueError) as exc:
            return {"status": "blocked", "url": url, "reason": str(exc)}
        if refresh and not allow_download:
            return {"status": "blocked", "url": url, "reason": "refresh_requires_download"}
        cached = self._cached(url, index)
        if not refresh and cached["status"] != "missing":
            return cached
        if not allow_download:
            return cached
        if self.fetch is None:
            return {"status": "blocked", "url": url, "reason": "no_explicit_fetcher"}
        try:
            fetched = self.fetch(url)
            if not isinstance(fetched, FetchResult):
                raise ValueError("fetcher_must_return_FetchResult")
            if type(fetched.status_code) is not int or fetched.status_code != 200:
                return {"status": "fetch_failed", "url": url, "reason": "http_status", "http_status": fetched.status_code}
            content_type = fetched.content_type.split(";", 1)[0].strip().lower()
            if content_type not in {"audio/mpeg", "audio/mp3", "audio/x-mpeg", "audio/x-mp3", "application/octet-stream"}:
                return {"status": "invalid_audio", "url": url, "reason": "unexpected_content_type"}
            if not isinstance(fetched.body, bytes) or not 0 < len(fetched.body) <= self.max_bytes:
                raise AudioValidationError("empty_or_oversized_fetch_body")
            return self._publish(url, fetched.body, index, fingerprint, "download")
        except AudioValidationError as exc:
            return {"status": "invalid_audio", "url": url, "reason": str(exc)}
        except Exception as exc:
            return {"status": "fetch_failed", "url": url, "reason": f"{type(exc).__name__}:{exc}"}

    def adopt(self, url, source_path, *, refresh=False):
        """Copy a declared existing MP3 into this cache; never alter its source."""
        try:
            url = self._url(url)
        except ValueError as exc:
            return {"status": "blocked", "url": "[rejected media URL]", "reason": str(exc)}
        try:
            index, fingerprint = self._index()
            cached = self._cached(url, index)
            if not refresh and cached["status"] != "missing":
                return cached
            body = _read_bounded(Path(source_path), self.max_bytes)
            return self._publish(url, body, index, fingerprint, "adopt")
        except AudioValidationError as exc:
            return {"status": "invalid_audio", "url": url, "reason": str(exc)}
        except (OSError, ValueError) as exc:
            return {"status": "blocked", "url": url, "reason": str(exc)}

    @contextmanager
    def _lock(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        lock = self.directory / ".media-cache.lock"
        token = uuid.uuid4().hex
        try:
            fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError as exc:
            raise _CacheConflict("cache_locked") from exc
        try:
            with os.fdopen(fd, "w") as output:
                output.write(token)
                output.flush()
                os.fsync(output.fileno())
            yield
        finally:
            if lock.exists() and lock.read_text() == token:
                lock.unlink()

    def _publish(self, url, body, expected_index, fingerprint, source):
        try:
            with self._lock():
                index, current_fingerprint = self._index()
                if index["revision"] != expected_index["revision"] or current_fingerprint != fingerprint:
                    raise _CacheConflict("cache_changed_during_fetch")
                temp_path = None
                try:
                    with tempfile.NamedTemporaryFile(dir=self.directory, prefix=".audio-", suffix=".mp3", delete=False) as output:
                        temp_path = Path(output.name)
                        output.write(body)
                        output.flush()
                        os.fsync(output.fileno())
                    metadata = validate_audio(temp_path, max_bytes=self.max_bytes, timeout=self.timeout)
                    filename = f"{metadata['sha256']}.mp3"
                    target = self.directory / filename
                    if target.exists():
                        try:
                            existing = validate_audio(target, max_bytes=self.max_bytes, timeout=self.timeout)
                        except (OSError, AudioValidationError) as exc:
                            raise _CacheConflict("existing_content_object_corrupt") from exc
                        if existing != metadata:
                            raise _CacheConflict("existing_content_object_corrupt")
                    else:
                        os.link(temp_path, target)
                    entry = {**metadata, "filename": filename}
                    index["entries"][url] = entry
                    index["revision"] += 1
                    self._write_index(index)
                    return {"status": "ready", "url": url, "path": target,
                            "source": source, "cache_revision": index["revision"], **metadata}
                finally:
                    if temp_path is not None:
                        temp_path.unlink(missing_ok=True)
        except _CacheConflict as exc:
            return {"status": "conflict", "url": url, "reason": str(exc)}
        except (OSError, ValueError) as exc:
            if isinstance(exc, AudioValidationError):
                return {"status": "invalid_audio", "url": url, "reason": str(exc)}
            return {"status": "cache_error", "url": url, "reason": str(exc)}

    def _write_index(self, index):
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=self.directory, prefix=".index-", suffix=".json", delete=False) as output:
                temporary = Path(output.name)
                payload = json.dumps(index, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")
                output.write(payload)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, self.directory / "index.json")
            directory_fd = os.open(self.directory, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
