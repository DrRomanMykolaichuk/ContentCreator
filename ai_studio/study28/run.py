"""Resume only a matching input, schedule, model identity and request."""

from .. import models
from ..reliability.run import load, save
from ..study25.calls import collect, token
from .protocol import PROFILES, config, requests


def capture(folder, profiles=PROFILES):
    if len({x["weights"] for x in PROFILES}) != len(PROFILES):
        raise ValueError("Duplicate weights")
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / "config.json"
    if path.exists() and load(path) != config():
        raise ValueError("New study requires a new directory")
    save(path, config())
    for who in profiles:
        if who not in PROFILES or models.identify(who["model"]) != who:
            raise ValueError("Model or weights changed")
        collect(folder / "calls", who, requests())


def expected():
    jobs = list(requests())
    for who in PROFILES:
        for req in jobs:
            yield token(who, *req), who, req
