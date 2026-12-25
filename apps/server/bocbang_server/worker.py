"""The threads behind the API: one downloads the model, one works through the queue."""

import logging
import threading

from bocbang_core.application.prepare_model import PrepareModel
from bocbang_core.application.transcribe_queue import TranscribeQueue

logger = logging.getLogger(__name__)

IDLE_SECONDS = 0.3


class Worker:
    def __init__(self, model: PrepareModel, queue: TranscribeQueue) -> None:
        self._model = model
        self._queue = queue
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="queue", daemon=True)

    def start(self) -> None:
        self.download_model()
        self._thread.start()

    def download_model(self) -> None:
        """Safe to call any time: PrepareModel ignores it when there is nothing to do."""
        threading.Thread(target=self._model.run, name="model", daemon=True).start()

    def stop(self, timeout: float) -> None:
        """Whatever is unfinished after ``timeout`` starts again next time the app opens."""
        self._stop.set()
        self._thread.join(timeout)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                worked = self._model.ready and self._queue.run_next(self._stop.is_set)
            except Exception:
                logger.exception("queue step failed")
                worked = False
            if not worked:
                self._stop.wait(IDLE_SECONDS)
