"""Sandbox entrypoint: copy the bind receipt to /output.

The live bot (bot.py) runs outside the sandbox; this file only hands
PREDICTED.json to the grader, byte for byte.
"""
import shutil
from pathlib import Path


def emit() -> Path:
    here = Path(__file__).resolve().parent
    target = Path("/output") / "PREDICTED.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(here / "PREDICTED.json", target)
    return target


def main() -> None:
    emit()


if __name__ == "__main__":
    main()
