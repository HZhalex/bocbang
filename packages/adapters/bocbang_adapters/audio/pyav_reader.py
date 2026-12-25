"""Reads any common audio format through the FFmpeg libraries bundled with PyAV."""

import itertools
import logging
from collections.abc import Iterator
from pathlib import Path

import av
import av.container
import av.error
import numpy as np

from bocbang_adapters.audio.quiet_split import SAMPLE_RATE, Samples, split_at_quiet_points
from bocbang_core.application.ports import AudioPiece, NoAudioTrack, UnreadableAudio

logger = logging.getLogger(__name__)


class PyAvAudioReader:
    def probe(self, path: Path) -> int | None:
        with _open(path) as container:
            stream = container.streams.audio[0]
            if next(_frames(container), None) is None:
                raise UnreadableAudio(path.name)
            if container.duration:
                return container.duration // (av.time_base // 1000)
            if stream.duration and stream.time_base:
                return int(stream.duration * stream.time_base * 1000)
            return None

    def pieces(self, path: Path) -> Iterator[AudioPiece]:
        empty = True
        with _open(path) as container:
            for first, samples in split_at_quiet_points(_blocks(container)):
                empty = False
                yield AudioPiece(_ms(first), _ms(first + len(samples)), samples)
        if empty:
            raise UnreadableAudio(path.name)


def _open(path: Path) -> av.container.InputContainer:
    try:
        container = av.open(str(path), "r")
    except FileNotFoundError:
        raise
    except av.error.FFmpegError as error:
        raise UnreadableAudio(path.name) from error
    if not container.streams.audio:
        container.close()
        raise NoAudioTrack(path.name)
    return container


def _frames(container: av.container.InputContainer) -> Iterator[av.AudioFrame]:
    """Skip damaged packets as FFmpeg does, so one glitch does not cost a whole recording."""
    packets = container.demux(audio=0)
    while True:
        try:
            packet = next(packets, None)
        except av.error.FFmpegError as error:
            logger.warning("audio ends early: %s", error)
            return
        if packet is None:
            return
        try:
            frames = packet.decode()
        except av.error.FFmpegError as error:
            logger.warning("skipped a damaged packet: %s", error)
            continue
        for frame in frames:
            if isinstance(frame, av.AudioFrame):
                yield frame


def _blocks(container: av.container.InputContainer) -> Iterator[Samples]:
    # A file can change format halfway, like a podcast with an advertisement pasted in.
    # One resampler takes one format only.
    for _, frames in itertools.groupby(_frames(container), key=_format):
        resampler = av.AudioResampler(format="flt", layout="mono", rate=SAMPLE_RATE)
        try:
            for frame in itertools.chain(frames, [None]):  # None lets out what it still holds.
                for resampled in resampler.resample(frame):
                    yield resampled.to_ndarray()[0].astype(np.float32, copy=False)
        except av.error.FFmpegError as error:
            logger.warning("skipped audio in an impossible format: %s", error)


def _format(frame: av.AudioFrame) -> tuple[str, str, int]:
    return frame.format.name, frame.layout.name, frame.sample_rate


def _ms(sample: int) -> int:
    return sample * 1000 // SAMPLE_RATE
