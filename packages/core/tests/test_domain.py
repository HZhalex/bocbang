from datetime import UTC, datetime

import pytest

from bocbang_core.domain.file_names import clean_file_name, unique_names
from bocbang_core.domain.job import FailureReason, InvalidTransition, Job, JobStatus
from bocbang_core.domain.layout import (
    CUE_LINE_CHARS,
    CUE_MAX_LINES,
    CUE_MAX_MS,
    cues,
    ends_sentence,
    paragraphs,
)
from bocbang_core.domain.transcript import Segment, Transcript, Word

NOW = datetime(2026, 12, 25, tzinfo=UTC)


def spoken(text: str, start_ms: int = 0, word_ms: int = 300) -> Segment:
    texts = text.split()
    words = tuple(
        Word(start_ms + i * word_ms, start_ms + (i + 1) * word_ms, word)
        for i, word in enumerate(texts)
    )
    return Segment(start_ms, start_ms + len(texts) * word_ms, " ".join(texts), words)


class TestTimedWords:
    def test_uses_engine_times_when_complete(self) -> None:
        segment = spoken("Good morning, everyone.")
        assert segment.timed_words() == segment.words

    def test_never_loses_a_word_the_engine_could_not_time(self) -> None:
        segment = Segment(1_000, 2_000, "one two three", (Word(1_000, 1_100, "one"),))
        words = segment.timed_words()
        assert [word.text for word in words] == ["one", "two", "three"]
        assert words[0].start_ms == 1_000
        assert words[-1].end_ms == 2_000

    def test_silence_has_no_words(self) -> None:
        assert Segment(0, 5_000, "").timed_words() == ()


class TestParagraphs:
    def test_breaks_at_a_long_pause_after_a_sentence(self) -> None:
        found = paragraphs(Transcript((spoken("First idea."), spoken("Second idea.", 2_000))))
        assert [(p.start_ms, p.text) for p in found] == [
            (0, "First idea."),
            (2_000, "Second idea."),
        ]

    def test_does_not_break_mid_sentence(self) -> None:
        found = paragraphs(Transcript((spoken("I was going to"), spoken("say something.", 9_000))))
        assert [p.text for p in found] == ["I was going to say something."]

    def test_a_title_is_not_the_end_of_a_sentence(self) -> None:
        found = paragraphs(Transcript((spoken("Ask Mr."), spoken("Quilter.", 9_000))))
        assert len(found) == 1

    def test_splits_a_long_speech_without_pauses(self) -> None:
        text = " ".join(["This sentence has exactly seven words here."] * 40)
        found = paragraphs(Transcript((spoken(text),)))
        assert len(found) > 1
        assert " ".join(p.text for p in found) == text
        assert all(p.text.endswith(".") for p in found)

    def test_empty(self) -> None:
        assert paragraphs(Transcript()) == ()

    @pytest.mark.parametrize(
        ("word", "expected"),
        [("done.", True), ('done."', True), ("really?", True), ("Dr.", False), ("well,", False)],
    )
    def test_ends_sentence(self, word: str, expected: bool) -> None:
        assert ends_sentence(word) is expected


class TestCues:
    def test_fit_on_screen_and_keep_every_word(self) -> None:
        text = (
            "Good morning, everyone. Last week we looked at how a single buyer decides what "
            "a thing is worth. Today we put a few thousand of those buyers in one market and "
            "watch what happens to the price."
        )
        found = cues(Transcript((spoken(text),)))
        assert " ".join(" ".join(cue.lines) for cue in found) == text
        for cue in found:
            assert len(cue.lines) <= CUE_MAX_LINES
            assert all(len(line) <= CUE_LINE_CHARS for line in cue.lines)
            assert cue.end_ms - cue.start_ms <= CUE_MAX_MS

    def test_slow_speech_is_limited_by_time(self) -> None:
        found = cues(Transcript((spoken("one two three four five six", word_ms=2_000),)))
        assert all(cue.end_ms - cue.start_ms <= CUE_MAX_MS for cue in found)

    def test_a_pause_starts_a_new_cue(self) -> None:
        found = cues(Transcript((spoken("Yes."), spoken("No.", 5_000))))
        assert [cue.lines for cue in found] == [("Yes.",), ("No.",)]

    def test_a_word_longer_than_a_line_is_kept_whole(self) -> None:
        word = "x" * 60
        assert cues(Transcript((spoken(word),)))[0].lines == (word,)


class TestJob:
    job = Job(id="a", file_name="a.mp3", created_at=NOW, duration_ms=60_000)

    def test_normal_life(self) -> None:
        done = self.job.start().advance(30_000).advance(61_500).finish(NOW)
        assert done.status is JobStatus.DONE
        assert done.duration_ms == 61_500

    def test_progress_never_goes_back(self) -> None:
        assert self.job.start().advance(500).advance(100).processed_ms == 500

    def test_only_engine_failures_can_be_retried(self) -> None:
        assert self.job.fail(FailureReason.ENGINE_FAILED, NOW).requeue() == self.job
        with pytest.raises(InvalidTransition):
            self.job.fail(FailureReason.UNREADABLE_AUDIO, NOW).requeue()

    def test_refuses_impossible_steps(self) -> None:
        with pytest.raises(InvalidTransition):
            self.job.finish(NOW)
        with pytest.raises(InvalidTransition):
            self.job.start().start()
        with pytest.raises(InvalidTransition):
            self.job.requeue()
        with pytest.raises(InvalidTransition):
            self.job.start().finish(NOW).fail(FailureReason.ENGINE_FAILED, NOW)


class TestFileNames:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("Bài giảng 04.mp3", "Bài giảng 04.mp3"),
            ("Pho\u0309ng va\u0302\u0301n.mp3", "Ph\u1ecfng v\u1ea5n.mp3"),
            (r"C:\Users\me\talk.wav", "talk.wav"),
            ("../../etc/passwd", "passwd"),
            ('what?<is>:"this".mp3', "whatisthis.mp3"),
            ("line\nbreak.mp3", "linebreak.mp3"),
            ("  .. ", "audio"),
            ("", "audio"),
        ],
    )
    def test_clean(self, raw: str, expected: str) -> None:
        assert clean_file_name(raw) == expected

    def test_long_name_keeps_its_ending(self) -> None:
        name = clean_file_name("a" * 400 + ".mp3")
        assert len(name) == 180
        assert name.endswith(".mp3")

    def test_unique_ignores_case_like_windows(self) -> None:
        assert unique_names(["a.txt", "A.txt", "a.txt", "a (2).txt"]) == [
            "a.txt",
            "A (2).txt",
            "a (3).txt",
            "a (2) (2).txt",
        ]
