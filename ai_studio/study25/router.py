"""Freeze choices on previous topics only. Do not rank on a held-out response."""

from .. import models
from ..study22 import base
from ..study23.blind import questions
from .cases import FAMILIES
from .panel import JUDGES


def profile(rows, probes):
    scores = {}
    for i, family in enumerate(FAMILIES):
        topics = [f"T{n + 1:02}" for n in range(i * 10, i * 10 + 10)]
        clean = [r for r in rows if r["topic"] in topics and r["condition"] == "clean"]
        bad = [r for r in rows if r["topic"] in topics and r["condition"] != "clean"]
        if len(clean) != 10 or len(bad) != 30:
            raise ValueError("Incomplete calibration")
        accuracy = 0
        for t in topics:
            qs = questions(base(int(t[1:]) - 1)["course"])[1:]
            expected = [q["options"].splitlines()[int(q["key"]) - 1] for q in qs]
            accuracy += int(probes[t] == expected)
        scores[family] = {"expert": accuracy / 10}
        for role in JUDGES:
            specificity = sum(r["codes"][role] == "PASS" for r in clean) / 10
            located = (
                sum(r["codes"][role] == str(r["proposed"][0]["lesson"]) for r in bad)
                / 30
            )
            # Alignment sees neither keys nor explanations. The mutations do not affect it.
            scores[family][role] = (
                specificity
                if role == "alignment"
                else round((specificity + located) / 2, 6)
            )
    return scores


def choose(candidates, family, author=None):
    """Try only the pinned, non-author local reviewers. A tie prefers the first."""
    usable = []
    for entry in candidates:
        identity = entry["identity"]
        if identity["provider"] != "ollama-local" or not identity["weights"]:
            raise ValueError("Missing local weights")
        if author is not None:
            try:
                models.assert_pair(author, identity)
            except ValueError:
                continue
        usable.append(entry)
    if not usable:
        raise ValueError("No independent reviewer")
    return {
        role: max(usable, key=lambda x: x["scores"][family][role])["identity"]["model"]
        for role in ("expert", *JUDGES)
    }


def policy():
    from pathlib import Path

    from ..reliability.run import load

    return load(Path(__file__).with_name("policy.json"))


def assign(author, family):
    """Only explicitly enabled, calibrated local models can receive course data."""
    catalogue = models.catalogue()
    available = []
    for entry in policy():
        identity = entry["identity"]
        name = identity["model"]
        if (
            catalogue.get(name, {}).get("digest") == identity["digest"]
            and models.identify(name) == identity
        ):
            available.append(entry)
    try:
        names = choose(available, family, author)
    except ValueError as exc:
        raise ValueError(
            "Немає незалежної локальної моделі з вагами серії 2.5. Перевірте версії або оберіть ручний режим."
        ) from exc
    by_name = {x["identity"]["model"]: x["identity"] for x in available}
    return {"family": family, "roles": {k: by_name[v] for k, v in names.items()}}
