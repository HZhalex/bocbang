"""Opens the window."""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

import webview

from bocbang_desktop.closing import may_close
from bocbang_desktop.local_server import LocalServer
from bocbang_desktop.paths import data_dir, web_dir
from bocbang_desktop.save import PageApi
from bocbang_desktop.windows import (
    AlreadyOpen,
    SingleInstance,
    announce_open,
    ask,
    has_webview2,
    keep_awake,
    show_message,
    shutting_down,
)
from bocbang_server.app import create_app
from bocbang_server.services import Services, build_services

logger = logging.getLogger(__name__)

ALREADY_OPEN = "Bóc Băng đang mở rồi. Hãy tìm cửa sổ ở thanh dưới màn hình."
NEEDS_WEBVIEW2 = (
    "Máy này thiếu Microsoft Edge WebView2 nên chưa mở được Bóc Băng.\n\n"
    "Hãy tải bản miễn phí tại https://go.microsoft.com/fwlink/p/?LinkId=2124703, "
    "cài xong rồi mở lại."
)
FAILED = "Bóc Băng gặp lỗi và phải đóng. Chi tiết nằm trong file:\n{log}"


def main() -> None:
    announce_open()
    folder = data_dir()
    log = _log_to(folder / "logs")
    if not has_webview2():
        show_message(NEEDS_WEBVIEW2)
        return
    try:
        with SingleInstance(folder / "bocbang.lock"):
            _run(folder)
    except AlreadyOpen:
        show_message(ALREADY_OPEN)
    except Exception:
        logger.exception("the app stopped")
        show_message(FAILED.format(log=log))
    logging.shutdown()
    # The model may still be in the middle of a piece. Its result is not needed: that file
    # starts again next time, and saved text is already in the database.
    os._exit(0)


def _run(folder: Path) -> None:
    services = build_services(folder, keep_awake=keep_awake)
    with LocalServer(create_app(services, web_dir())) as server:
        # tools/check_package.py reads the address from here.
        logger.info("serving at %s", server.url)
        port = os.environ.get("BOCBANG_DEBUG_PORT")
        if port:
            webview.settings["REMOTE_DEBUGGING_PORT"] = int(port)
        webview.create_window(
            "Bóc Băng",
            server.url,
            js_api=PageApi(services.export, _ask_path),
            width=1200,
            height=760,
            min_size=(860, 560),
            background_color="#0E4A4C",
            text_select=True,
        )
        webview.windows[0].events.closing += lambda: _may_close(services)
        webview.start(gui="edgechromium")


def _may_close(services: Services) -> bool:
    if shutting_down():
        return True
    window: Any = webview.windows[0].native
    return may_close(services.manage.all(), lambda text: ask(text, window.Handle.ToInt64()))


def _ask_path(name: str) -> Path | None:
    # Knowing the type, Windows puts the ending back when the user types a name without it.
    ending = Path(name).suffix
    chosen = webview.windows[0].create_file_dialog(
        webview.FileDialog.SAVE, save_filename=name, file_types=(f"File {ending[1:]} (*{ending})",)
    )
    if not chosen:
        return None
    return Path(chosen if isinstance(chosen, str) else chosen[0])


def _log_to(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "bocbang.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[RotatingFileHandler(path, maxBytes=1_000_000, backupCount=2, encoding="utf-8")],
    )
    return path


if __name__ == "__main__":
    main()
