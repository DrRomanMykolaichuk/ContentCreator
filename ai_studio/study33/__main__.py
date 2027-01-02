"""Calibrate, run, resume or reconstruct AI Studio 3.3 locally."""
from ..study31.__main__ import cli
from .kit import write
from .report import pack, replay
from .run import Session, execute

if __name__ == "__main__":
    cli("33", __doc__, Session, execute, pack, replay, write)
