"""Downloads the model once, resuming after a lost connection or a closed app."""

import errno
import hashlib
import http.client
import logging
import shutil
import ssl
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path

import truststore

from bocbang_adapters.model_store.catalog import ModelFile
from bocbang_core.application.ports import CorruptDownload, DiskFull, NoNetwork

logger = logging.getLogger(__name__)

CHUNK = 1024 * 1024
TIMEOUT_SECONDS = 30
ATTEMPTS_WITHOUT_PROGRESS = 5
# Room left over for the user's own files and for uploaded audio.
SPARE_BYTES = 500 * 1024 * 1024


class HttpModelStore:
    def __init__(
        self,
        directory: Path,
        model: ModelFile,
        sleep: Callable[[float], None] = time.sleep,
        spare_bytes: int = SPARE_BYTES,
    ) -> None:
        self._model = model
        self._sleep = sleep
        self._spare_bytes = spare_bytes
        self.path = directory / model.file_name
        self._part = directory / f"{model.file_name}.part"
        # A new Windows gets most root certificates only when a program asks Windows to check one.
        # Python checks by itself and never asks, so the download would fail there.
        self._tls = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

    @property
    def total_bytes(self) -> int:
        return self._model.size

    def installed(self) -> bool:
        """The checksum was verified before the file got this name, so its size is enough here."""
        return self.path.is_file() and self.path.stat().st_size == self._model.size

    def install(self, on_progress: Callable[[int], None], on_verify: Callable[[], None]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self._received() > self._model.size:
            self._part.unlink()
        self._require_space()
        self._download(on_progress)
        on_verify()
        with self._part.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()
        if digest != self._model.sha256:
            self._part.unlink()
            raise CorruptDownload(digest)
        self._part.replace(self.path)

    def _received(self) -> int:
        return self._part.stat().st_size if self._part.exists() else 0

    def _require_space(self) -> None:
        needed = self._model.size - self._received() + self._spare_bytes
        if shutil.disk_usage(self.path.parent).free < needed:
            raise DiskFull

    def _download(self, on_progress: Callable[[int], None]) -> None:
        attempts_left = ATTEMPTS_WITHOUT_PROGRESS
        while (before := self._received()) < self._model.size:
            try:
                self._fetch_from(before, on_progress)
            except (OSError, http.client.HTTPException) as error:
                if isinstance(error, OSError) and error.errno == errno.ENOSPC:
                    raise DiskFull from error
                logger.warning("download interrupted at %d bytes: %s", self._received(), error)
            if self._received() > before:
                attempts_left = ATTEMPTS_WITHOUT_PROGRESS
                continue
            attempts_left -= 1
            if attempts_left == 0:
                raise NoNetwork
            self._sleep(2.0 ** (ATTEMPTS_WITHOUT_PROGRESS - attempts_left))

    def _fetch_from(self, offset: int, on_progress: Callable[[int], None]) -> None:
        # The URL is a constant from the catalog, never user input.
        request = urllib.request.Request(self._model.url)  # noqa: S310
        if offset:
            request.add_header("Range", f"bytes={offset}-")
        answer = urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS, context=self._tls)  # noqa: S310
        with answer as response:
            resumed = response.status == http.client.PARTIAL_CONTENT
            received = offset if resumed else 0
            with self._part.open("ab" if resumed else "wb") as file:
                while chunk := response.read(CHUNK):
                    file.write(chunk)
                    received += len(chunk)
                    on_progress(received)
