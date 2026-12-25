"""Holds uploaded audio on disk until it has been transcribed."""

import contextlib
from pathlib import Path
from typing import BinaryIO

_SUFFIX = ".audio"


class FileSources:
    """Files are named by job id only. The user's own file name never becomes a path."""

    def __init__(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self._directory = directory

    def create(self, job_id: str) -> BinaryIO:
        return self.path(job_id).open("wb")

    def path(self, job_id: str) -> Path:
        return self._directory / f"{job_id}{_SUFFIX}"

    def delete(self, job_id: str) -> None:
        # Windows refuses while the file is being read. The queue tries again when it is done with
        # the file, and once more the next time the app starts.
        with contextlib.suppress(PermissionError):
            self.path(job_id).unlink(missing_ok=True)

    def ids(self) -> list[str]:
        return [path.stem for path in self._directory.glob(f"*{_SUFFIX}")]
