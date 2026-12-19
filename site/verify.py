"""Independent reference for the synthetic two-criterion example. Python 3.9+.
Adapt the reference AND the authored cases when changing the mathematical task.
"""
from itertools import product
from pathlib import Path
import json
import sys


def reference(d):
    def front(rows):
        return sorted(k for k, x, y, *_ in rows if all(
            a > x or b < y or (x, y) == (a, b) for _, a, b, *_ in rows))

    def winner(rows, cap):
        items = [(y, -x, k) for k, x, y, *_ in rows if x <= cap]
        if not items:
            raise ValueError("No feasible decision")
        return max(items)[2]

    def optimum(discount):
        scores = []
        for path in product(d["rows"], repeat=len(d["limits"])):
            cost = sum(1 if discount and a[0] == "C" else a[3] for a in path)
            if cost <= d["budget"] and all(r[1] <= m for r, m in zip(path, d["limits"])):
                scores.append(sum(r[2] for r in path))
        return max(scores), len(scores)

    r, p, e = d["rows"], d["trainer"], d["exam"]
    cap = d["practiceCap"]
    qualified = [a for a in p if a[1] <= cap]
    lo, hi, step = d["slider"]
    threshold = min(v for v in range(lo, hi+1, step)
                    if any(x <= v and y >= d["target"] for k, x, y, c in r))
    peak = max((y, -x) for k, x, y in qualified)
    results = [optimum(False), optimum(True)]
    params = d["extension"]
    by_id = {row[0]: row for row in r}
    points = [100*q - params["penalty"]*t for k,t,q,c in r if k in ("B","D")]
    paid = [row for row in r if row[3] <= params["credit"]]
    def late(time):
        return sum(w for ds,w in ((0,100-params["probability"]),(params["delay"],params["probability"]))
                   if time+ds > d["cap"])
    pairs = "".join(winner(r,by_id[k][1]) for k in "DAEB")
    extension = [pairs,*points,winner(paid,d["cap"]),late(by_id["B"][1]),late(by_id["D"][1])]
    return dict(extension=extension, front="".join(front(r)), winner=winner(r, d["cap"]),
                below=winner(r, d["cap"]-1), threshold=threshold,
                guided=["".join(front(p)), "".join(front(qualified)),
                        "".join(sorted(k for k, x, y in qualified if (y, -x) == peak))],
                games=[a for a,b in results], routes=[b for a,b in results],
                exam=["".join(front(e))] + [winner(e, m) for m in d["examCaps"]])


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/"assets/spec.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    result = reference(data)
    print(json.dumps(result, ensure_ascii=False))
    if result != data["expected"]:
        sys.exit("STOP. Independent results differ. Review the data, teaching scenario and intended key.")

