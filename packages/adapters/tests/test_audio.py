import itertools
import wave
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest

from bocbang_adapters.audio.pyav_reader import PyAvAudioReader
from bocbang_adapters.audio.quiet_split import (
    MAX_PIECE,
    SAMPLE_RATE,
    Samples,
    split_at_quiet_points,
)
from bocbang_core.application.ports import AudioPiece, NoAudioTrack, UnreadableAudio

READER = PyAvAudioReader()
FIXTURES = Path(__file__).parent / "fixtures"
FORMATS = ["aac", "aiff", "amr", "flac", "m4a", "mp3", "mp4", "ogg", "opus", "wav", "webm", "wma"]


def upload(folder: Path, content: bytes) -> Path:
    """Uploads are stored without their extension, so the format must be found from the content."""
    path = folder / "upload.audio"
    path.write_bytes(content)
    return path


def tone(kind: str) -> bytes:
    return (FIXTURES / f"tone.{kind}").read_bytes()


def silence(folder: Path, frames: int, channels: int = 1) -> Path:
    path = folder / "silence.audio"
    with wave.open(str(path), "wb") as output:
        output.setparams((channels, 2, SAMPLE_RATE, 0, "NONE", ""))
        output.writeframes(bytes(2 * channels * frames))
    return path


def samples(piece: AudioPiece) -> Samples:
    return np.frombuffer(piece.samples, dtype=np.float32)


@pytest.mark.parametrize("kind", FORMATS)
def test_reads_common_formats(tmp_path: Path, kind: str) -> None:
    path = upload(tmp_path, tone(kind))
    [piece] = READER.pieces(path)
    assert piece.start_ms == 0
    assert piece.end_ms == pytest.approx(3_000, abs=150)
    assert len(samples(piece)) == pytest.approx(piece.end_ms * SAMPLE_RATE / 1000, abs=16)
    assert 0.2 < np.abs(samples(piece)).max() < 0.7
    assert READER.probe(path) == pytest.approx(3_000, abs=150)


def test_long_audio_comes_in_pieces_that_cover_everything(tmp_path: Path) -> None:
    pieces = list(READER.pieces(silence(tmp_path, 100 * SAMPLE_RATE)))
    assert len(pieces) >= 3
    assert pieces[0].start_ms == 0
    assert pieces[-1].end_ms == 100_000
    assert all(a.end_ms == b.start_ms for a, b in itertools.pairwise(pieces))


@pytest.mark.parametrize("content", [b"", b"this is a text file, not audio " * 50])
def test_not_audio(tmp_path: Path, content: bytes) -> None:
    path = upload(tmp_path, content)
    with pytest.raises(UnreadableAudio):
        READER.probe(path)
    with pytest.raises(UnreadableAudio):
        list(READER.pieces(path))


def test_header_with_impossible_numbers(tmp_path: Path) -> None:
    with pytest.raises(UnreadableAudio):
        list(READER.pieces(silence(tmp_path, 1_000, channels=255)))


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        list(READER.pieces(tmp_path / "gone.audio"))


def test_video_without_sound() -> None:
    with pytest.raises(NoAudioTrack):
        READER.probe(FIXTURES / "silent.mp4")


def test_format_changes_halfway(tmp_path: Path) -> None:
    """Like a podcast with an advertisement pasted in front."""
    joined = tone("mp3") + (FIXTURES / "tone-mono.mp3").read_bytes()
    [piece] = READER.pieces(upload(tmp_path, joined))
    assert piece.end_ms == pytest.approx(6_000, abs=200)
    assert np.abs(samples(piece)[-SAMPLE_RATE:]).max() > 0.2


def test_cut_off_download_still_gives_what_is_there(tmp_path: Path) -> None:
    content = tone("mp3")
    [piece] = READER.pieces(upload(tmp_path, content[: len(content) // 2]))
    assert 1_200 < piece.end_ms < 1_800


def test_one_damaged_spot_does_not_lose_the_recording(tmp_path: Path) -> None:
    content = bytearray(tone("mp3"))
    middle = len(content) // 2
    content[middle : middle + 600] = b"\xff" * 600
    [piece] = READER.pieces(upload(tmp_path, bytes(content)))
    assert piece.end_ms > 2_700


def test_tags_in_an_old_encoding(tmp_path: Path) -> None:
    content = tone("mp3")
    assert b"TITLEMARK" in content
    path = upload(tmp_path, content.replace(b"TITLEMARK", b"\xc3\x28\xa0\xa1\xff\xfe\xe2\x28\xa1"))
    assert READER.probe(path) is not None


class TestQuietSplit:
    @staticmethod
    def blocks(audio: Samples, size: int = 1_024) -> Iterator[Samples]:
        for start in range(0, len(audio), size):
            yield audio[start : start + size]

    @staticmethod
    def noise(seconds: float) -> Samples:
        random = np.random.default_rng(1)
        return random.uniform(-0.5, 0.5, int(seconds * SAMPLE_RATE)).astype(np.float32)

    @pytest.mark.parametrize("seconds", [0.5, 34.9, 35.0, 35.1, 70.0, 121.3])
    @pytest.mark.parametrize("block", [1_024, 50 * SAMPLE_RATE])
    def test_no_sample_is_lost_or_repeated(self, seconds: float, block: int) -> None:
        audio = self.noise(seconds)
        pieces = list(split_at_quiet_points(self.blocks(audio, block)))
        assert np.array_equal(np.concatenate([piece for _, piece in pieces]), audio)
        assert all(len(piece) <= MAX_PIECE for _, piece in pieces)
        position = 0
        for start, piece in pieces:
            assert start == position
            position += len(piece)

    def test_cuts_inside_the_pause(self) -> None:
        audio = self.noise(60)
        audio[32 * SAMPLE_RATE : 33 * SAMPLE_RATE] = 0
        _, (second_start, _) = split_at_quiet_points(self.blocks(audio))
        assert 32 * SAMPLE_RATE <= second_start <= 33 * SAMPLE_RATE

    def test_drops_a_sliver_the_engine_would_reject(self) -> None:
        assert list(split_at_quiet_points([np.zeros(320, dtype=np.float32)])) == []
        assert list(split_at_quiet_points([])) == []
