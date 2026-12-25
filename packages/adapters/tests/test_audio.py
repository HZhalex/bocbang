import itertools
from collections.abc import Iterator
from pathlib import Path

import av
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
FORMATS = [
    ("mp3", "libmp3lame"),
    ("mp4", "aac"),
    ("wav", "pcm_s16le"),
    ("flac", "flac"),
    ("ogg", "libopus"),
    ("webm", "libopus"),
    ("adts", "aac"),
]


def encode(
    path: Path, container: str, codec: str, seconds: float = 3.0, title: str | None = None
) -> Path:
    """A real 48 kHz stereo file, like a phone or a recorder makes."""
    rate = 48_000
    wave = (0.3 * np.sin(2 * np.pi * 440 * np.arange(int(rate * seconds)) / rate)).astype("float32")
    with av.open(str(path), "w", format=container) as output:
        if title is not None:
            output.metadata["title"] = title
        stream = output.add_stream(codec, rate=rate, layout="stereo")
        assert isinstance(stream, av.AudioStream)
        encoder = stream.codec_context
        frame = av.AudioFrame.from_ndarray(np.stack([wave, wave]), format="fltp", layout="stereo")
        frame.sample_rate = rate
        resampler = av.AudioResampler(
            encoder.format, encoder.layout, rate, frame_size=encoder.frame_size or 1024
        )
        for piece in [*resampler.resample(frame), *resampler.resample(None)]:
            output.mux(stream.encode(piece))
        output.mux(stream.encode(None))
    return path


def samples(piece: AudioPiece) -> Samples:
    return np.frombuffer(piece.samples, dtype=np.float32)


def check_three_second_tone(path: Path) -> None:
    [piece] = READER.pieces(path)
    assert piece.start_ms == 0
    assert piece.end_ms == pytest.approx(3_000, abs=100)
    assert len(samples(piece)) == pytest.approx(3 * SAMPLE_RATE, abs=SAMPLE_RATE * 0.1)
    assert 0.2 < np.abs(samples(piece)).max() < 0.7


@pytest.mark.parametrize(("container", "codec"), FORMATS)
def test_reads_common_formats(tmp_path: Path, container: str, codec: str) -> None:
    # Uploads are stored without their extension, so the format must be found from the content.
    path = encode(tmp_path / "upload.audio", container, codec)
    check_three_second_tone(path)
    duration = READER.probe(path)
    assert duration is not None
    if container != "adts":  # Raw AAC has no length field; FFmpeg can only guess.
        assert duration == pytest.approx(3_000, abs=100)


@pytest.mark.parametrize("name", ["tone.ogg", "tone.wma"])
def test_reads_formats_pyav_cannot_write(tmp_path: Path, name: str) -> None:
    path = tmp_path / "upload.audio"
    path.write_bytes((FIXTURES / name).read_bytes())
    check_three_second_tone(path)
    assert READER.probe(path) == pytest.approx(3_000, abs=100)


def test_long_audio_comes_in_pieces_that_cover_everything(tmp_path: Path) -> None:
    path = encode(tmp_path / "long.audio", "flac", "flac", seconds=100)
    pieces = list(READER.pieces(path))
    assert len(pieces) >= 3
    assert pieces[0].start_ms == 0
    assert pieces[-1].end_ms == pytest.approx(100_000, abs=50)
    assert all(a.end_ms == b.start_ms for a, b in itertools.pairwise(pieces))


def test_not_audio(tmp_path: Path) -> None:
    path = tmp_path / "a.audio"
    for content in (b"", b"this is a text file, not audio " * 50):
        path.write_bytes(content)
        with pytest.raises(UnreadableAudio):
            READER.probe(path)
        with pytest.raises(UnreadableAudio):
            list(READER.pieces(path))


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        list(READER.pieces(tmp_path / "gone.audio"))


def test_video_without_sound(tmp_path: Path) -> None:
    path = tmp_path / "silent.audio"
    with av.open(str(path), "w", format="mp4") as output:
        stream = output.add_stream("mpeg4", rate=10)
        context = stream.codec_context
        context.width, context.height, context.pix_fmt = 64, 64, "yuv420p"
        for _ in range(5):
            image = np.zeros((64, 64, 3), dtype=np.uint8)
            output.mux(stream.encode(av.VideoFrame.from_ndarray(image)))
        output.mux(stream.encode(None))
    with pytest.raises(NoAudioTrack):
        READER.probe(path)


def test_cut_off_download_still_gives_what_is_there(tmp_path: Path) -> None:
    path = encode(tmp_path / "a.audio", "mp3", "libmp3lame", seconds=10)
    path.write_bytes(path.read_bytes()[: path.stat().st_size // 2])
    [piece] = READER.pieces(path)
    assert 4_000 < piece.end_ms < 6_000


def test_one_damaged_spot_does_not_lose_the_recording(tmp_path: Path) -> None:
    path = encode(tmp_path / "a.audio", "mp3", "libmp3lame", seconds=10)
    content = bytearray(path.read_bytes())
    middle = len(content) // 2
    content[middle : middle + 600] = b"\xff" * 600
    path.write_bytes(content)
    [piece] = READER.pieces(path)
    assert piece.end_ms > 9_000


def test_tags_in_an_old_encoding(tmp_path: Path) -> None:
    path = encode(tmp_path / "a.audio", "mp3", "libmp3lame", title="TITLEMARK")
    content = path.read_bytes()
    assert b"TITLEMARK" in content
    path.write_bytes(content.replace(b"TITLEMARK", b"\xc3\x28\xa0\xa1\xff\xfe\xe2\x28\xa1"))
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
