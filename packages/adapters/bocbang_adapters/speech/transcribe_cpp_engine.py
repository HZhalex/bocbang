"""Runs the speech model on the CPU through transcribe.cpp."""

import logging
import os
from pathlib import Path

import psutil
import transcribe_cpp

from bocbang_core.application.ports import AudioPiece, EngineError
from bocbang_core.domain.transcript import Segment, Word

logger = logging.getLogger(__name__)


def physical_cores() -> int:
    """Hyper-threads do not help here: on a 14-core, 18-thread CPU, 18 threads were far slower
    than 14. See docs/adr/0004.
    """
    return psutil.cpu_count(logical=False) or os.cpu_count() or 1


class TranscribeCppEngine:
    """Not thread-safe; only the queue thread uses it."""

    def __init__(self, model_path: Path, threads: int | None = None) -> None:
        self._model_path = model_path
        self._threads = threads or physical_cores()
        self._model: transcribe_cpp.Model | None = None
        self._session: transcribe_cpp.Session | None = None

    def transcribe(self, piece: AudioPiece) -> Segment:
        try:
            session = self._session or self._load()
            result = session.run(memoryview(piece.samples), language="en", timestamps="word")
        except (transcribe_cpp.OutputTruncated, transcribe_cpp.OutputRepetition) as error:
            # Up to 35 s of text is worth more than failing an hour-long file.
            logger.warning("partial text at %d ms: %s", piece.start_ms, error)
            if error.partial_result is None:
                return Segment(piece.start_ms, piece.end_ms, "")
            result = error.partial_result
        except (transcribe_cpp.TranscribeError, OSError) as error:
            raise EngineError(str(error)) from error
        return Segment(
            piece.start_ms, piece.end_ms, " ".join(result.text.split()), _words(piece, result)
        )

    def close(self) -> None:
        if self._session is not None:
            self._session.close()
        if self._model is not None:
            self._model.close()
        self._session = self._model = None

    def _load(self) -> transcribe_cpp.Session:
        """Loading waits for the first file, so the window opens at once."""
        self._model = transcribe_cpp.Model(self._model_path, backend="cpu")
        self._session = self._model.session(n_threads=self._threads)
        logger.info("model loaded, %d threads", self._threads)
        return self._session


def _words(piece: AudioPiece, result: transcribe_cpp.Result) -> tuple[Word, ...]:
    """Move times to the whole file's clock and make sure words never overlap."""
    words: list[Word] = []
    previous_end = piece.start_ms
    for word in result.words:
        start = max(previous_end, piece.start_ms + word.t0_ms)
        previous_end = max(start, piece.start_ms + word.t1_ms)
        words.append(Word(start, previous_end, word.text.strip()))
    return tuple(words)
