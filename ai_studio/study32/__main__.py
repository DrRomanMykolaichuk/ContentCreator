"""Calibrate, collect, resume or replay the AI Studio 3.2 comparison."""

from ..study31.__main__ import cli
from .kit import write
from .report import pack, replay
from .run import Session, execute

if __name__ == "__main__":
    cli("32", __doc__, Session, execute, pack, replay, write)
