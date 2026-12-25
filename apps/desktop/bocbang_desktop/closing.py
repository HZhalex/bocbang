"""Asks before closing the window would stop work the user is waiting for."""

from collections.abc import Callable, Iterable

from bocbang_core.domain.job import Job, JobStatus

UNFINISHED = (
    "Còn {count} file chưa bóc xong. Đóng bây giờ thì máy dừng lại, lần mở sau sẽ làm tiếp.\n\n"
    "Vẫn đóng Bóc Băng?"
)


def may_close(jobs: Iterable[Job], ask: Callable[[str], bool]) -> bool:
    count = sum(job.status in (JobStatus.QUEUED, JobStatus.RUNNING) for job in jobs)
    return count == 0 or ask(UNFINISHED.format(count=count))
