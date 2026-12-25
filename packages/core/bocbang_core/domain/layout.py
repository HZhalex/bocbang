"""Turns a stream of timed words into paragraphs for reading and cues for subtitles."""

import re
import textwrap
from dataclasses import dataclass

from bocbang_core.domain.transcript import Transcript, Word

PARAGRAPH_PAUSE_MS = 1_200
PARAGRAPH_LONG_CHARS = 500

# Netflix timed text guide: 42 characters a line, two lines, at most seven seconds.
CUE_LINE_CHARS = 42
CUE_MAX_LINES = 2
CUE_MAX_MS = 7_000
CUE_PAUSE_MS = 1_000

_SENTENCE_END = re.compile(r"[.!?][\"'”’)\]]*$")
_ABBREVIATIONS = frozenset(
    {"mr.", "mrs.", "ms.", "dr.", "prof.", "st.", "jr.", "sr.", "vs.", "e.g.", "i.e."}
)


@dataclass(frozen=True, slots=True)
class Paragraph:
    start_ms: int
    text: str


@dataclass(frozen=True, slots=True)
class Cue:
    start_ms: int
    end_ms: int
    lines: tuple[str, ...]


def ends_sentence(word: str) -> bool:
    return bool(_SENTENCE_END.search(word)) and word.lower() not in _ABBREVIATIONS


def paragraphs(transcript: Transcript) -> tuple[Paragraph, ...]:
    """Break only after a finished sentence: at a long pause, or once the paragraph is long."""
    result: list[Paragraph] = []
    current: list[Word] = []
    for word in transcript.words():
        if current and ends_sentence(current[-1].text):
            paused = word.start_ms - current[-1].end_ms >= PARAGRAPH_PAUSE_MS
            if paused or len(_text(current)) >= PARAGRAPH_LONG_CHARS:
                result.append(Paragraph(current[0].start_ms, _text(current)))
                current = []
        current.append(word)
    if current:
        result.append(Paragraph(current[0].start_ms, _text(current)))
    return tuple(result)


def cues(transcript: Transcript) -> tuple[Cue, ...]:
    result: list[Cue] = []
    current: list[Word] = []
    for word in transcript.words():
        if current and _starts_new_cue(current, word):
            result.append(_cue(current))
            current = []
        current.append(word)
    if current:
        result.append(_cue(current))
    return tuple(result)


def _starts_new_cue(current: list[Word], word: Word) -> bool:
    text = _text(current)
    return (
        word.start_ms - current[-1].end_ms >= CUE_PAUSE_MS
        or word.end_ms - current[0].start_ms > CUE_MAX_MS
        or len(_wrap(f"{text} {word.text}")) > CUE_MAX_LINES
        or (len(text) >= CUE_LINE_CHARS and ends_sentence(current[-1].text))
    )


def _cue(words: list[Word]) -> Cue:
    return Cue(words[0].start_ms, words[-1].end_ms, _balanced_lines(_text(words)))


def _balanced_lines(text: str) -> tuple[str, ...]:
    if len(text) <= CUE_LINE_CHARS or " " not in text:
        return (text,)
    spaces = [index for index, char in enumerate(text) if char == " "]
    middle = min(spaces, key=lambda index: max(index, len(text) - index - 1))
    return (text[:middle], text[middle + 1 :])


def _wrap(text: str) -> list[str]:
    return textwrap.wrap(text, CUE_LINE_CHARS, break_long_words=False, break_on_hyphens=False)


def _text(words: list[Word]) -> str:
    return " ".join(word.text for word in words)
