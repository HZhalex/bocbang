"""Which model file the app uses. See docs/adr/0002 for why this one."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ModelFile:
    file_name: str
    url: str
    size: int
    sha256: str


# The revision is pinned, so the file can never change under a released app.
COHERE_TRANSCRIBE_2 = ModelFile(
    file_name="cohere-transcribe-2.0-Q4_K_M.gguf",
    url=(
        "https://huggingface.co/handy-computer/cohere-transcribe-2.0-gguf/resolve/"
        "c5ee570b152bafdede71a08da15a10526d889209/cohere-transcribe-2.0-Q4_K_M.gguf"
    ),
    size=1_404_711_296,
    sha256="27ce7f9d9a69bf00353e8d69a17a4a79f070fad993a3e836ab76514589da8890",
)
