"""Compose two blind-exam papers from one shared rail compatibility snapshot.

A paper holds exactly one hole-qualified sample (squared distance at or under
the 12.0 fit limit) and one sample over the line, and every sample must carry
enough rated load.  Both papers of a sitting come from the same estimate and
the two classes never share a sample.  The sitting is issued only when both
papers can be built; otherwise neither paper is issued.

The recorded score of one sample is how far its squared distance sits from
the fit limit; a sample within one point of the limit is a critical sample.
The chosen assembly never loses to another valid assembly on both goals at
once: when one assembly has more critical samples and no wider total-score
gap it wins.  Remaining incomparable assemblies are settled by "more
critical samples first, then the closest totals", then by sample codes so
identical input always yields the same four samples.
"""
from typing import Any, Iterable

LIMIT = 12.0
CRITICAL_MARGIN = 1.0
QUALIFIED = "qualified"
OVER_LINE = "over_line"
CLASS_CODES = ("A", "B")


def item_score(distance_sq: float) -> float:
    """Points recorded for one sample: its distance from the fit limit."""
    return abs(float(distance_sq) - LIMIT)


def is_critical(distance_sq: float) -> bool:
    """A sample within one point of the limit is a critical sample."""
    return item_score(distance_sq) <= CRITICAL_MARGIN + 1e-9


def _item(candidate: dict[str, Any], slot: str) -> dict[str, Any]:
    distance = float(candidate["distance_sq"])
    return {
        "slot": slot,
        "spare_code": str(candidate["spare_code"]),
        "distance_sq": distance,
        "score": item_score(distance),
        "critical": is_critical(distance),
    }


def _paper(class_code: str, pair: dict[str, Any]) -> dict[str, Any]:
    return {
        "class_code": class_code,
        "items": [dict(item) for item in pair["items"]],
        "total_score": pair["total_score"],
        "critical_count": pair["critical_count"],
    }


def _split(candidates: Iterable[dict[str, Any]], excluded: set[str]):
    qualified: list[dict[str, Any]] = []
    over_line: list[dict[str, Any]] = []
    for candidate in sorted(candidates, key=lambda row: str(row["spare_code"])):
        code = str(candidate["spare_code"])
        if code in excluded or not candidate.get("supports_load"):
            continue
        distance = float(candidate["distance_sq"])
        (qualified if distance <= LIMIT else over_line).append(candidate)
    return qualified, over_line


def _pairs(qualified, over_line):
    pairs = []
    for hole in qualified:
        for overloaded in over_line:
            hole_item = _item(hole, QUALIFIED)
            line_item = _item(overloaded, OVER_LINE)
            pairs.append(
                {
                    "codes": (hole_item["spare_code"], line_item["spare_code"]),
                    "items": (hole_item, line_item),
                    "total_score": hole_item["score"] + line_item["score"],
                    "critical_count": int(hole_item["critical"]) + int(line_item["critical"]),
                }
            )
    return pairs


def compose(
    candidates: Iterable[dict[str, Any]], excluded: Iterable[str] = ()
) -> dict[str, Any] | None:
    """Return the preferred two-paper assembly for one estimate snapshot.

    ``candidates`` are estimate rows (``spare_code``, ``distance_sq`` and
    ``supports_load``).  ``excluded`` holds samples already lectured in this
    sitting, which neither paper may use.  ``None`` means the sitting cannot
    issue both papers and therefore issues neither.
    """
    qualified, over_line = _split(candidates, {str(code) for code in excluded})
    if len(qualified) < 2 or len(over_line) < 2:
        return None

    pairs = _pairs(qualified, over_line)
    best: dict[str, Any] | None = None
    best_key: tuple[Any, ...] | None = None
    for index, left in enumerate(pairs):
        for right in pairs[index + 1:]:
            if set(left["codes"]) & set(right["codes"]):
                continue
            # The class labels are interchangeable; giving A the smaller pair
            # collapses mirrored assemblies into a single deterministic result.
            if left["codes"] > right["codes"]:
                first, second = right, left
            else:
                first, second = left, right
            critical = first["critical_count"] + second["critical_count"]
            imbalance = abs(first["total_score"] - second["total_score"])
            key = (-critical, imbalance, first["codes"], second["codes"])
            # A smaller key can never be dominated on (more critical, closer
            # totals) by another valid assembly, so the winner is already
            # Pareto-optimal and needs no separate frontier pass.
            if best_key is None or key < best_key:
                best_key = key
                best = {
                    "papers": [_paper(CLASS_CODES[0], first), _paper(CLASS_CODES[1], second)],
                    "critical_count": critical,
                    "imbalance": imbalance,
                }
    return best
