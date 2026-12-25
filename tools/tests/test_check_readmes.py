from pathlib import PurePosixPath

from check_readmes import problems


def check(project: dict[str, str]) -> list[str]:
    files = {PurePosixPath(name): text for name, text in project.items()}
    return problems(files, files.__getitem__)


def test_a_folder_that_explains_everything_is_fine() -> None:
    project = {"README.md": "[core](core/README.md)", "core/README.md": "job.py", "core/job.py": ""}
    assert check(project) == []


def test_folder_without_readme() -> None:
    assert check({"README.md": "core", "core/job.py": ""}) == ["core: no README.md"]


def test_folder_that_only_holds_folders_needs_one_too() -> None:
    assert check({"README.md": "apps", "apps/web/README.md": ""}) == ["apps: no README.md"]


def test_new_file_nobody_wrote_about() -> None:
    project = {"README.md": "a.py", "a.py": "", "b.py": ""}
    assert check(project) == ["README.md: does not mention b.py"]


def test_dead_links() -> None:
    project = {
        "README.md": "[web](https://example.com) [here](docs) [gone](docs/adr.md#why)",
        "docs/README.md": "[up](../README.md) [out](../other.md)",
    }
    assert check(project) == [
        "README.md: dead link docs/adr.md",
        "docs/README.md: dead link ../other.md",
    ]
