"""Cut long audio into pieces the model can take, without cutting through a word.

Follows the reference processor of Cohere Transcribe 2: pieces of at most 35 s, cut at the quietest
100 ms in the last 5 s. The model's published accuracy was measured with that rule.
"""

from collections.abc import Iterable, Iterator

import numpy as np
from numpy.typing import NDArray

type Samples = NDArray[np.float32]

SAMPLE_RATE = 16_000
MAX_PIECE = 35 * SAMPLE_RATE
SEARCH = 5 * SAMPLE_RATE
WINDOW = SAMPLE_RATE // 10
# The engine rejects anything up to 20 ms.
SLIVER = SAMPLE_RATE // 50


def split_at_quiet_points(blocks: Iterable[Samples]) -> Iterator[tuple[int, Samples]]:
    """Yield ``(first sample, samples)``. Holds at most one piece plus one block in memory."""
    start, length = 0, 0
    waiting: list[Samples] = []
    for block in blocks:
        waiting.append(block)
        length += len(block)
        if length <= MAX_PIECE:
            continue
        audio = np.concatenate(waiting)
        while len(audio) > MAX_PIECE:
            cut = _quietest_point(audio[:MAX_PIECE])
            yield start, audio[:cut]
            start += cut
            audio = audio[cut:]
        waiting, length = [audio], len(audio)
    if length > SLIVER:
        yield start, np.concatenate(waiting)


def _quietest_point(audio: Samples) -> int:
    first = len(audio) - SEARCH
    windows = audio[first:].reshape(-1, WINDOW)
    energy = np.square(windows, dtype=np.float64).mean(axis=1)
    return first + int(energy.argmin()) * WINDOW + WINDOW // 2
