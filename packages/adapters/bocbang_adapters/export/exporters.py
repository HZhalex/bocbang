"""Turns a transcript into the files people open."""

import zipfile
from io import BytesIO

import docx

from bocbang_core.domain.layout import cues, paragraphs
from bocbang_core.domain.transcript import Transcript

# Windows line ends, so older versions of Notepad show line breaks too.
_NEWLINE = "\r\n"


class TxtExporter:
    media_type = "text/plain; charset=utf-8"

    def render(self, title: str, transcript: Transcript) -> bytes:
        text = (_NEWLINE * 2).join(paragraph.text for paragraph in paragraphs(transcript))
        return (text + _NEWLINE).encode()


class SrtExporter:
    media_type = "application/x-subrip; charset=utf-8"

    def render(self, title: str, transcript: Transcript) -> bytes:
        blocks = [
            _NEWLINE.join(
                [str(number), f"{_clock(cue.start_ms)} --> {_clock(cue.end_ms)}", *cue.lines, ""]
            )
            for number, cue in enumerate(cues(transcript), start=1)
        ]
        return _NEWLINE.join(blocks).encode()


class DocxExporter:
    media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    def render(self, title: str, transcript: Transcript) -> bytes:
        document = docx.Document()
        document.core_properties.title = title
        document.core_properties.author = ""
        document.core_properties.comments = ""
        document.add_heading(title, level=1)
        for paragraph in paragraphs(transcript):
            document.add_paragraph(paragraph.text)
        output = BytesIO()
        document.save(output)
        return output.getvalue()


class ZipArchiver:
    media_type = "application/zip"

    def pack(self, files: list[tuple[str, bytes]]) -> bytes:
        output = BytesIO()
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, content in files:
                archive.writestr(name, content)
        return output.getvalue()


def _clock(ms: int) -> str:
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"
