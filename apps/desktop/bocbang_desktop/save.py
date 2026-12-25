"""Saves exports through the Windows "Save as" dialog.

The page could let the browser download them, but download managers such as IDM, common in
Vietnam, take browser downloads over and cancel them. See docs/adr/0006.
"""

import logging
from collections.abc import Callable
from pathlib import Path

from bocbang_core.application.export_transcripts import ExportTranscripts, NothingToExport
from bocbang_core.application.manage_jobs import JobNotFound
from bocbang_core.application.ports import ExportFormat

logger = logging.getLogger(__name__)

type AskPath = Callable[[str], Path | None]


class PageApi:
    """The page calls these methods as ``window.pywebview.api``."""

    def __init__(self, export: ExportTranscripts, ask_path: AskPath) -> None:
        # pywebview publishes every attribute that has no leading underscore.
        self._export = export
        self._ask_path = ask_path

    def save(self, job_id: str | None, export_format: str) -> str:
        """Save one file, or all finished files when ``job_id`` is None."""
        try:
            chosen = ExportFormat(export_format)
            file = self._export.one(job_id, chosen) if job_id else self._export.all(chosen)
            path = self._ask_path(file.name)
            if path is None:
                return "cancelled"
            path.write_bytes(file.content)
        except (OSError, JobNotFound, NothingToExport):
            logger.exception("could not save")
            return "failed"
        return "saved"
