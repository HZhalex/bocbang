"""What the speech engine produced, independent of any file format."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Word:
    start_ms: int
    end_ms: int
    text: str


@dataclass(frozen=True, slots=True)
class Segment:
    """The text of one continuous piece of audio."""

    start_ms: int
    end_ms: int
    text: str
    words: tuple[Word, ...] = ()

    def timed_words(self) -> tuple[Word, ...]:
        """Every word of ``text`` with a time.

        The engine can fail to time some words. The text is always right, so when the timed words
        do not reproduce it, times are estimated from word length instead of dropping words.
        """
        if self.words and " ".join(word.text for word in self.words) == self.text:
            return self.words
        return self._estimated_words()

    def _estimated_words(self) -> tuple[Word, ...]:
        texts = self.text.split()
        total = sum(len(text) for text in texts)
        words: list[Word] = []
        seen = 0
        for text in texts:
            start = self._at(seen, total)
            seen += len(text)
            words.append(Word(start, self._at(seen, total), text))
        return tuple(words)

    def _at(self, seen: int, total: int) -> int:
        return self.start_ms + (self.end_ms - self.start_ms) * seen // total


@dataclass(frozen=True, slots=True)
class Transcript:
    segments: tuple[Segment, ...] = ()

    def words(self) -> tuple[Word, ...]:
        return tuple(word for segment in self.segments for word in segment.timed_words())
