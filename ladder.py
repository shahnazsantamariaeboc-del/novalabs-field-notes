"""Compare public scores with the score reconstructed from displayed fields."""
import json
from collections import Counter
from pathlib import Path
from sys import argv

def audit(entries):
    rows = sorted(entries, key=lambda row: row["rank"])
    signs = Counter()
    flips, ties, rating_reversals = [], [], []
    last = None
    for i, row in enumerate(rows, 1):
        rank, rating, rd, score = (row[k] for k in ("rank", "rating", "rd", "score"))
        if not all(type(n) is int for n in (rank, rating, rd, score)):
            raise ValueError("Expected integers from the public ladder")
        if rank != i or rd < 0:
            raise ValueError("Missing rank, duplicate rank or invalid RD")
        rebuilt = rating - 2 * max(rd, 25)
        signs[score - rebuilt] += 1
        if last is not None:
            before, estimated = last
            if before["score"] < score:
                raise ValueError("Scores increase down the published ladder")
            if before["score"] > score:
                pair = (i - 1, i)
                if before["rating"] < rating:
                    rating_reversals.append(pair)
                if estimated < rebuilt:
                    flips.append(pair)
                if estimated == rebuilt:
                    ties.append(pair)
        last = (row, rebuilt)
    if len(rows) < 2:
        raise ValueError("Need at least two rows")
    return {"rows": len(rows), "difference": dict(sorted(signs.items())),
            "reversed": flips, "new_ties": ties,
            "higher_rating_lower_rank": len(rating_reversals)}

if __name__ == "__main__":
    data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    print(json.dumps(audit(data["entries"]), indent=2))
