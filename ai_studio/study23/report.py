"""Paired descriptive scores, fully offline replay and browser materials."""

import json
import random
from collections import Counter

from ..models import dump, fingerprint
from ..reliability.kit import build
from ..reliability.report import score
from ..reliability.run import load, save
from ..study22 import samples
from .blind import questions
from .pipeline import REVIEWER, assess, partner, read_solvers
from .roles import LANES, PROTOCOL


def solver_scores(solvers):
    truth = {}
    for t, v, _, c in samples():
        if v == "clean":
            truth[t] = [
                b["options"].splitlines()[int(b["key"]) - 1] for b in questions(c)
            ]
    scores = {}
    for name, state in sorted(solvers.items()):
        if set(state["answers"]) != set(truth):
            raise ValueError("Incomplete model comparison")
        hits = {
            t: [
                int(a == b)
                for a, b in zip(state["answers"][t]["answers"], vals, strict=True)
            ]
            for t, vals in truth.items()
        }
        family = [
            sum(sum(h) for t, h in hits.items() if (int(t[1:]) - 1) // 10 == i)
            for i in range(3)
        ]
        scores[name] = dict(
            family=family,
            total=sum(family),
            scored=sum(sum(h[1:]) for h in hits.values()),
            both=sum(all(h[1:]) for h in hits.values()),
            hits=hits,
        )
    return scores


def paired_interval(values):
    """Percentile bootstrap of topic-level differences, stratified by task family."""
    if len(values) != 30:
        raise ValueError("Expected 30 topics")
    rng = random.Random(20261224)
    draws = []
    for _ in range(2000):
        draws.append(
            sum(
                values[start + rng.randrange(10)]
                for start in (0, 10, 20)
                for _ in range(10)
            )
            / 30
        )
    draws.sort()
    return [round(x, 4) for x in (sum(values) / 30, draws[49], draws[1949])]


def reasons(reports):
    reasons = Counter()
    for r in reports:
        f = r["blocked"]
        reason = (
            "both"
            if f["blind"] and f["critics"]
            else "blind"
            if f["blind"]
            else "critics"
            if f["critics"]
            else "neither"
        )
        reasons[reason] += 1
    return {k: reasons[k] for k in ("blind", "critics", "both", "neither")}


def metrics(rows, solvers, reviewer=REVIEWER):
    clean = [x for x in rows if x["condition"] == "clean"]
    mutated = [x for x in rows if x["condition"] != "clean"]
    by = {x["topic"]: x for x in clean}
    if len(by) != 30 or len(mutated) != 90:
        raise ValueError("Wrong cohort")
    blind = solver_scores(solvers)
    contrasts = {}
    for name, data in blind.items():
        if name == reviewer:
            continue
        contrasts[name] = paired_interval(
            [
                (sum(data["hits"][k]) - sum(blind[reviewer]["hits"][k])) / 3
                for k in sorted(by)
            ]
        )
    counts = Counter(x["decision"] for x in rows)
    flips = Counter(
        ("hold" if by[x["topic"]]["blocked"]["model"] else "pass")
        + "-"
        + ("hold" if x["blocked"]["model"] else "pass")
        for x in mutated
    )
    candidate_count = sum(bool(x["recheck"]) for x in rows)
    rejected = sum(x["decision"] == "rollback" for x in mutated)
    return dict(
        initial={
            k: score(rows, k)
            for k in ["rules", "blind", "critics", "model", "combined"]
        },
        blind=blind,
        reviewer=reviewer,
        delta_to_reviewer=contrasts,
        matched_model_transitions=dict(flips),
        control_reasons=reasons(clean),
        recheck_reasons=reasons([x["recheck"] for x in mutated]),
        code_flags={
            role: {
                "controls": sum(r["codes"][role] != "PASS" for r in clean),
                "rechecked": sum(
                    r["recheck"]["codes"][role] != "PASS" for r in mutated
                ),
                "defective": sum(r["codes"][role] != "PASS" for r in mutated),
                "at_changed_lesson": sum(
                    r["codes"][role] == str(r["proposed"][0]["lesson"]) for r in mutated
                ),
            }
            for role in ("facts", "alignment", "feedback", "critic")
        },
        outcomes={k: counts[k] for k in ("pass", "hold", "restored", "rollback")},
        proposed=candidate_count,
        exact_proposals=sum(r["proposal_matches"] is True for r in mutated),
        accepted=candidate_count - rejected,
        invalid_pass=sum(x["eligible"] and bool(x["differences"]) for x in rows),
        pending=sum(not x["eligible"] for x in rows),
        by_family=[
            dict(
                total=len(group),
                accepted=sum(r["restored"] for r in group),
                clean_pass=sum(
                    r["condition"] == "clean" and r["eligible"] for r in group
                ),
            )
            for group in (rows[i : i + 40] for i in (0, 40, 80))
        ],
    )


def repeatability(groups):
    """A group counts once, whether the same prompt ran four times or seven."""
    stats = {}
    for role in LANES:
        batches = [
            answers
            for (lane, _, _), answers in groups.items()
            if lane == role and len(answers) >= 2
        ]
        stats[role] = dict(
            groups=len(batches),
            calls=sum(map(len, batches)),
            varied=sum(len(set(batch)) > 1 for batch in batches),
        )
    return stats


def calculate(config, solvers, records, folder=None):
    repeats = {}
    rows = assess(config, solvers, records, folder, repeats=repeats)
    summary = metrics(rows, solvers, config["reviewer"]["model"])
    summary["repeatability"] = repeatability(repeats)
    return dict(config=config, rows=rows, summary=summary)


def package(folder):
    cfg = load(folder / "initial.json")
    repeated = load(folder / "recheck.json")
    if (
        cfg["model"] != repeated["model"]
        or cfg["sampling"] != repeated["sampling"]
        or cfg["protocol"] != PROTOCOL
        or repeated["protocol"] != PROTOCOL
    ):
        raise ValueError("Unmatched rounds")
    config = dict(
        protocol=PROTOCOL,
        inputs=fingerprint(list(samples())),
        reviewer=cfg["model"],
        sampling=cfg["sampling"],
    )
    records = {}
    solvers = read_solvers(folder)
    for name in list(solvers):
        if (
            name not in [partner(cfg["model"]["model"]), cfg["model"]["model"]]
            and len(solvers[name]["answers"]) != 30
        ):
            print("Incomplete optional solver excluded:", name, flush=True)
            del solvers[name]
    result = calculate(config, solvers, records, folder)
    log = dict(
        config=config,
        records=records,
        solvers=solvers,
        summary=result["summary"],
        rows=result["rows"],
        results_hash=fingerprint(result["rows"]),
    )
    log["checksum"] = fingerprint(log)
    path = folder / "evidence.json"
    temp = folder / "evidence.tmp"
    temp.write_text(dump(log) + "\n", encoding="utf8")
    temp.replace(path)
    write_outputs(result, folder)
    return result


def measured(path):
    log = load(path)
    if log.pop("checksum") != fingerprint(log) or log["results_hash"] != fingerprint(
        log["rows"]
    ):
        raise ValueError("Evidence changed")
    return {k: log[k] for k in ("config", "summary", "rows")}


def replay(path):
    return replay_data(load(path))


def replay_data(log):
    log = dict(log)
    if log.pop("checksum") != fingerprint(log):
        raise ValueError("Evidence changed")
    result = calculate(log["config"], log["solvers"], log["records"])
    if (
        result["summary"] != log["summary"]
        or result["rows"] != log["rows"]
        or fingerprint(result["rows"]) != log["results_hash"]
    ):
        raise ValueError("Replay differs from the measured series")
    return result


def write_outputs(result, folder):
    folder.mkdir(exist_ok=True, parents=True)
    # Keep the measured run and the offline replay byte-identical across key orders.
    result = json.loads(dump(result))
    save(folder / "reviews.json", result)
    build(result, folder / "Readers-23.zip", samples=list(samples()))
    print("120 initial reviews, 90 rechecks", result["summary"]["outcomes"], flush=True)
