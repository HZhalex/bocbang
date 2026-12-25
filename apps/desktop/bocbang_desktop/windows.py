"""Small pieces of Windows the app depends on."""

import ctypes
import msvcrt
import winreg
from collections.abc import Iterator
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path
from types import TracebackType
from typing import BinaryIO

_WEBVIEW2 = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
_WEBVIEW2_KEYS = (
    (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\{_WEBVIEW2}"),
    (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\{_WEBVIEW2}"),
    (winreg.HKEY_CURRENT_USER, rf"SOFTWARE\{_WEBVIEW2}"),
)

_ES_CONTINUOUS = 0x80000000
_ES_SYSTEM_REQUIRED = 0x1
_SM_SHUTTINGDOWN = 0x2000
_MB_YESNO, _MB_QUESTION, _MB_INFORMATION, _MB_SECOND_IS_DEFAULT = 0x4, 0x20, 0x40, 0x100
_IDYES = 6
_SW_RESTORE = 9
_APP_WINDOW = "WindowsForms"
TITLE = "Bóc Băng"


class AlreadyOpen(Exception):
    pass


class SingleInstance:
    """Two copies would work on the same queue. Windows frees the lock even after a crash."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._file: BinaryIO | None = None

    def __enter__(self) -> "SingleInstance":
        self._path.parent.mkdir(parents=True, exist_ok=True)
        file = self._path.open("wb")
        try:
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            file.close()
            raise AlreadyOpen from error
        self._file = file
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        if self._file is not None:
            self._file.close()


def bring_to_front() -> bool:
    """Show the window that is open already. Return False when there is none."""
    user32 = ctypes.windll.user32
    kind = ctypes.create_unicode_buffer(256)
    window = 0
    while window := user32.FindWindowExW(None, wintypes.HWND(window), None, TITLE):
        user32.GetClassNameW(window, kind, len(kind))
        # A folder that is open in Explorer can have the same title. A window that is closing
        # is hidden first.
        if kind.value.startswith(_APP_WINDOW) and user32.IsWindowVisible(window):
            if user32.IsIconic(window):
                user32.ShowWindow(window, _SW_RESTORE)
            user32.SetForegroundWindow(window)
            return True
    return False


def announce_open() -> None:
    """Setup and Uninstall wait while this exists: AppMutex in packaging/installer.iss."""
    ctypes.windll.kernel32.CreateMutexW(None, False, "BocBang")


def has_webview2() -> bool:
    """Part of Windows 11; a few Windows 10 machines lack it."""
    for root, path in _WEBVIEW2_KEYS:
        try:
            with winreg.OpenKey(root, path) as key:
                version, _ = winreg.QueryValueEx(key, "pv")
        except OSError:
            continue
        if version and version != "0.0.0.0":  # noqa: S104  a version number, not an address
            return True
    return False


@contextmanager
def keep_awake() -> Iterator[None]:
    """Stops this machine from going to sleep by itself. The screen may still turn off.

    Windows ignores this after a while on laptops that run on battery, and when the lid closes.
    """
    set_state = ctypes.windll.kernel32.SetThreadExecutionState
    set_state(_ES_CONTINUOUS | _ES_SYSTEM_REQUIRED)
    try:
        yield
    finally:
        set_state(_ES_CONTINUOUS)


def end_process() -> None:
    """End at once. ``os._exit`` waits two seconds for .NET, which the window is made with."""
    kernel32 = ctypes.windll.kernel32
    kernel32.TerminateProcess(wintypes.HANDLE(kernel32.GetCurrentProcess()), 0)


def shutting_down() -> bool:
    return bool(ctypes.windll.user32.GetSystemMetrics(_SM_SHUTTINGDOWN))


def show_message(text: str) -> None:
    ctypes.windll.user32.MessageBoxW(None, text, TITLE, _MB_INFORMATION)


def ask(text: str, window: int) -> bool:
    """Yes or no, in front of the given window. Enter means no."""
    buttons = _MB_YESNO | _MB_QUESTION | _MB_SECOND_IS_DEFAULT
    answer: int = ctypes.windll.user32.MessageBoxW(wintypes.HWND(window), text, TITLE, buttons)
    return answer == _IDYES
