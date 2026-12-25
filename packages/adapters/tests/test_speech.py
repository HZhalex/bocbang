import itertools
import os
import re
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from bocbang_adapters.audio.pyav_reader import PyAvAudioReader
from bocbang_adapters.speech.transcribe_cpp_engine import TranscribeCppEngine, physical_cores
from bocbang_core.application.ports import AudioPiece, EngineError
from bocbang_core.domain.transcript import Transcript

FIXTURES = Path(__file__).parent / "fixtures"
MODEL = os.environ.get("BOCBANG_TEST_MODEL")


def test_never_uses_hyper_threads() -> None:
    assert 1 <= physical_cores() <= (os.cpu_count() or 1)


def test_missing_model_is_an_engine_error(tmp_path: Path) -> None:
    engine = TranscribeCppEngine(tmp_path / "missing.gguf")
    with pytest.raises(EngineError):
        engine.transcribe(AudioPiece(0, 1_000, b"\0" * 64_000))


@pytest.fixture(scope="module")
def engine() -> Iterator[TranscribeCppEngine]:
    engine = TranscribeCppEngine(Path(MODEL or ""))
    yield engine
    engine.close()


@pytest.mark.real_model
@pytest.mark.skipif(MODEL is None, reason="đặt BOCBANG_TEST_MODEL để chạy với model thật")
class TestRealModel:
    def test_real_speech(self, engine: TranscribeCppEngine) -> None:
        pieces = list(PyAvAudioReader().pieces(FIXTURES / "librispeech.flac"))
        assert len(pieces) == 2, "the clip must be long enough to cross a cut"
        started = time.perf_counter()
        segments = tuple(engine.transcribe(piece) for piece in pieces)
        speed = pieces[-1].end_ms / 1000 / (time.perf_counter() - started)
        expected = (FIXTURES / "librispeech.txt").read_text(encoding="utf-8")
        rate = word_error_rate(expected, " ".join(segment.text for segment in segments))
        print(f"\nword error rate {rate:.2%}, {speed:.1f}x real time")
        assert rate <= 0.05

        words = Transcript(segments).words()
        assert all(segment.words == segment.timed_words() for segment in segments)
        assert all(a.end_ms <= b.start_ms for a, b in itertools.pairwise(words))
        assert words[-1].end_ms <= pieces[-1].end_ms + 500

    def test_silence_gives_no_made_up_text(self, engine: TranscribeCppEngine) -> None:
        assert engine.transcribe(AudioPiece(0, 5_000, b"\0" * 4 * 80_000)).text == ""


def word_error_rate(expected: str, actual: str) -> float:
    """Levenshtein distance over words, ignoring case and punctuation."""
    reference, spoken = (_plain(text) for text in (expected, actual))
    row = list(range(len(spoken) + 1))
    for i, word in enumerate(reference, start=1):
        diagonal, row[0] = row[0], i
        for j, other in enumerate(spoken, start=1):
            diagonal, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, diagonal + (word != other))
    return row[-1] / len(reference)


def _plain(text: str) -> list[str]:
    text = text.lower().replace("mr.", "mister")
    return re.sub(r"[^a-z' ]", " ", text).split()
