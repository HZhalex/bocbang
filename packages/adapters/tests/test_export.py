import zipfile
from io import BytesIO

import docx

from bocbang_adapters.export.exporters import DocxExporter, SrtExporter, TxtExporter, ZipArchiver
from bocbang_core.domain.transcript import Segment, Transcript, Word

HOUR = 3_600_000
TALK = Transcript(
    (
        Segment(0, 900, "First idea.", (Word(40, 400, "First"), Word(400, 900, "idea."))),
        Segment(
            HOUR,
            HOUR + 900,
            "It’s second.",
            (
                Word(HOUR + 61_005, HOUR + 61_400, "It’s"),
                Word(HOUR + 61_400, HOUR + 61_900, "second."),
            ),
        ),
    )
)


def test_txt() -> None:
    assert TxtExporter().render("Talk", TALK).decode() == "First idea.\r\n\r\nIt’s second.\r\n"


def test_srt() -> None:
    assert SrtExporter().render("Talk", TALK).decode() == (
        "1\r\n00:00:00,040 --> 00:00:00,900\r\nFirst idea.\r\n"
        "\r\n"
        "2\r\n01:01:01,005 --> 01:01:01,900\r\nIt’s second.\r\n"
    )


def test_docx_opens_and_names_nobody_as_author() -> None:
    document = docx.Document(BytesIO(DocxExporter().render("Bài giảng 04", TALK)))
    assert [p.text for p in document.paragraphs] == ["Bài giảng 04", "First idea.", "It’s second."]
    assert document.core_properties.title == "Bài giảng 04"
    assert document.core_properties.author == ""


def test_recording_without_speech() -> None:
    empty = Transcript((Segment(0, 5_000, ""),))
    assert SrtExporter().render("Talk", empty) == b""
    assert TxtExporter().render("Talk", empty) == b"\r\n"
    assert docx.Document(BytesIO(DocxExporter().render("Talk", empty))).paragraphs[0].text == "Talk"


def test_zip_keeps_vietnamese_names() -> None:
    packed = ZipArchiver().pack([("Bài giảng 04.txt", b"one"), ("Phỏng vấn.txt", b"two")])
    with zipfile.ZipFile(BytesIO(packed)) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == ["Bài giảng 04.txt", "Phỏng vấn.txt"]
        assert archive.read("Phỏng vấn.txt") == b"two"
