"""Local collection. Reuse only validated responses from the exact schedule."""

from .. import models
from ..reliability.run import load, save
from ..study25.calls import collect, token
from .protocol import config, IDENTITIES, requests


def capture(folder, identities=IDENTITIES):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "config.json"
    spec = config()
    if path.exists() and load(path) != spec:
        raise ValueError("Use a new directory for a different experiment")
    save(path, spec)
    models.assert_pair(*IDENTITIES)
    for who in identities:
        if who not in IDENTITIES or models.identify(who["model"]) != who:
            raise ValueError("Unexpected local weights")
        collect(folder / "calls", who, requests())


def expected():
    for who in IDENTITIES:
        for req in requests():
            yield token(who, *req), who, req
