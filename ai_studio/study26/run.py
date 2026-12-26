"""Bound local capture with per-call resume. Logs belong outside the repository."""

from itertools import chain

from .. import models
from ..reliability.run import load, save
from ..study25.calls import collect, token
from .protocol import IDENTITIES, config, confirmations, schedule


def requests():
    return chain(schedule(), confirmations())


def capture(folder, identities=IDENTITIES):
    folder.mkdir(parents=True, exist_ok=True)
    spec = config()
    path = folder / "config.json"
    if path.exists() and load(path) != spec:
        raise ValueError("Use a fresh directory for a different series")
    save(path, spec)
    models.assert_pair(*IDENTITIES)
    for identity in identities:
        if identity not in IDENTITIES or models.identify(identity["model"]) != identity:
            raise ValueError("The local weights must match the pinned profile")
        collect(folder / "calls", identity, requests())


def records(folder):
    if load(folder / "config.json") != config():
        raise ValueError("Protocol has changed")
    return {
        key: load(folder / "calls" / (key + ".json"))
        for identity in IDENTITIES
        for req in requests()
        for key in [token(identity, *req)]
    }
