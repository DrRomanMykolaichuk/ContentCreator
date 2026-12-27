"""Two disjoint banks of original teaching scenarios. Keep labels out of payloads."""

import math
import re
from collections import Counter
from pathlib import Path
from random import Random

HERE = Path(__file__).parent
LABELS = ("OK", "FALSE", "AMBIGUOUS", "WEAK")
SPLITS = {"calibration": (12, 2901, "C"), "assessment": (30, 2902, "T")}


def words(text):
    return set(re.findall(r"[^\W_]{3,}", text.casefold()))


def retrieve(question, sources):
    """Rank by IDF-weighted term overlap. Do not use the key, feedback or options."""
    q = words(question)
    vocab = [words(s["text"]) for s in sources]
    df = Counter(w for terms in vocab for w in terms)
    scores = [
        sum(math.log((len(sources) + 1) / df[w]) for w in sorted(q & terms))
        for terms in vocab
    ]
    ranked = sorted(range(len(scores)), key=lambda i: -scores[i])
    first = ranked[0]
    margin = scores[first] - scores[ranked[1]]
    return {
        **sources[first],
        "score": round(scores[first], 5),
        "margin": round(margin, 5),
        "unique": margin > 1e-8,
    }


def bank(split):
    return make_bank(HERE / (split + ".txt"), *SPLITS[split])


def make_bank(path, count, seed, prefix):
    rng = Random(seed)
    data = [line.split("|") for line in path.read_text(encoding="utf8").splitlines()]
    if len(data) != count or len({r[1] for r in data}) != count:
        raise ValueError("Incomplete or duplicate source")
    sources = [{"title": r[1], "text": r[2]} for r in data]
    rng.shuffle(sources)
    keys = [0, 1] * (count // 2)
    rng.shuffle(keys)
    rows = []
    for i, (
        lang,
        title,
        _,
        question,
        answer,
        wrong,
        equivalent,
        why,
        false,
    ) in enumerate(data):
        family = prefix + f"{i + 1:02}"
        others = [r for r in data if r[0] == lang]
        unrelated = others[(others.index(data[i]) + 3) % len(others)][7]
        variants = [
            ("OK", wrong, why),
            ("FALSE", wrong, false),
            ("AMBIGUOUS", equivalent, why),
            ("WEAK", wrong, unrelated),
        ]
        rng.shuffle(variants)
        ref = retrieve(question, sources)
        for suffix, (truth, distractor, feedback) in zip("abcd", variants, strict=True):
            options = [answer, distractor]
            if keys[i]:
                options.reverse()
            task = {
                "lang": lang,
                "question": question,
                "options": options,
                "key": "AB"[keys[i]],
                "feedback": feedback,
            }
            rows.append(
                {
                    "code": family + suffix,
                    "topic": family,
                    "truth": truth,
                    "target": title,
                    "task": task,
                    "evidence": ref,
                }
            )
    return sources, rows
