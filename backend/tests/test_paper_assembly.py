import itertools
import random

import pytest

from domain.paper_assembly import compose, is_critical, item_score


def candidate(code, distance, load=True):
    return {"spare_code": code, "distance_sq": distance, "supports_load": load}


def assembly_sets(result):
    return [[item["spare_code"] for item in paper["items"]] for paper in result["papers"]]


def test_scores_are_distance_from_the_twelve_point_limit():
    assert item_score(11.25) == pytest.approx(0.75)
    assert item_score(13.4) == pytest.approx(1.4)


def test_one_point_from_the_limit_counts_as_critical():
    assert is_critical(11.0)
    assert is_critical(12.5)
    assert is_critical(13.0)
    assert not is_critical(10.99)
    assert not is_critical(13.01)


def test_each_paper_gets_one_qualified_and_one_over_line_item():
    result = compose(
        [
            candidate("H1", 1.0),
            candidate("H2", 2.0),
            candidate("O1", 13.5),
            candidate("O2", 20.0),
        ]
    )
    assert result is not None
    for paper in result["papers"]:
        slots = sorted(item["slot"] for item in paper["items"])
        assert slots == ["over_line", "qualified"]


def test_four_samples_are_distinct_and_come_from_one_estimate():
    result = compose(
        [
            candidate("H1", 1.0),
            candidate("H2", 2.0),
            candidate("O1", 13.5),
            candidate("O2", 20.0),
        ]
    )
    codes = [item["spare_code"] for paper in result["papers"] for item in paper["items"]]
    assert len(codes) == 4
    assert len(set(codes)) == 4


def test_load_short_samples_are_never_used():
    result = compose(
        [
            candidate("H1", 1.0),
            candidate("H2", 2.0),
            candidate("O1", 13.5),
            candidate("O2", 20.0, load=False),
            candidate("O3", 15.0),
        ]
    )
    codes = {item["spare_code"] for paper in result["papers"] for item in paper["items"]}
    assert "O2" not in codes


def test_lectured_samples_are_avoided_by_both_papers():
    result = compose(
        [
            candidate("H1", 1.0),
            candidate("H2", 2.0),
            candidate("H3", 3.0),
            candidate("O1", 13.5),
            candidate("O2", 20.0),
            candidate("O3", 15.0),
        ],
        excluded=["H1", "O1"],
    )
    codes = {item["spare_code"] for paper in result["papers"] for item in paper["items"]}
    assert codes == {"H2", "H3", "O2", "O3"}


def test_sitting_is_not_issued_when_two_papers_cannot_be_assembled():
    assert compose([candidate("H1", 1.0), candidate("O1", 13.5)]) is None
    assert compose(
        [candidate("H1", 1.0), candidate("H2", 2.0), candidate("O1", 13.5)]
    ) is None
    assert (
        compose(
            [
                candidate("H1", 1.0),
                candidate("H2", 2.0),
                candidate("O1", 13.5),
                candidate("O2", 20.0),
            ],
            excluded=["H1", "O1"],
        )
        is None
    )


def test_more_critical_samples_are_preferred():
    # Only H1 (11.5) and O1 (12.5) are critical, so the best feasible result
    # pairs one critical sample with a non-critical one on each paper.
    result = compose(
        [
            candidate("H1", 11.5),
            candidate("H2", 2.0),
            candidate("O1", 12.5),
            candidate("O2", 30.0),
        ]
    )
    assert result["critical_count"] == 2
    for paper in result["papers"]:
        assert sum(item["critical"] for item in paper["items"]) == 1


def test_closer_totals_break_ties_between_equally_critical_assemblies():
    # All four samples are critical, so the critical count stays at four for
    # the assembly that pairs H1 with O2 and H2 with O1 (scores 0.9+0.5 and
    # 0.3+0.8); that pairing leaves a 0.3 gap, the closest of the options.
    result = compose(
        [
            candidate("H1", 11.1),
            candidate("H2", 11.7),
            candidate("O1", 12.8),
            candidate("O2", 12.5),
        ]
    )
    totals = sorted(paper["total_score"] for paper in result["papers"])
    assert result["critical_count"] == 4
    assert totals[1] - totals[0] == pytest.approx(0.3)


def test_a_dominated_assembly_is_never_selected():
    rng = random.Random(20261207)
    for _ in range(200):
        rows = [candidate(f"H{i}", rng.uniform(0.5, 11.5)) for i in range(4)]
        rows += [candidate(f"O{i}", rng.uniform(12.5, 30.0)) for i in range(3)]
        result = compose(rows)
        chosen_critical = result["critical_count"]
        chosen_imbalance = result["imbalance"]
        distances = {row["spare_code"]: row["distance_sq"] for row in rows}
        holes = [row["spare_code"] for row in rows[:4]]
        overs = [row["spare_code"] for row in rows[4:]]
        alternatives = []
        for left_hole, left_over in itertools.product(holes, overs):
            for right_hole, right_over in itertools.product(holes, overs):
                codes = {left_hole, left_over, right_hole, right_over}
                if len(codes) != 4:
                    continue
                critical = sum(
                    is_critical(distances[c])
                    for c in (left_hole, left_over, right_hole, right_over)
                )
                totals = (
                    item_score(distances[left_hole]) + item_score(distances[left_over]),
                    item_score(distances[right_hole]) + item_score(distances[right_over]),
                )
                alternatives.append((critical, abs(totals[0] - totals[1])))
        assert any(
            c == chosen_critical and abs(i - chosen_imbalance) < 1e-9
            for c, i in alternatives
        )
        dominated = [
            (c, i)
            for c, i in alternatives
            if c >= chosen_critical
            and i <= chosen_imbalance
            and (c > chosen_critical or i < chosen_imbalance)
        ]
        assert not dominated, (chosen_critical, chosen_imbalance, dominated)


def test_identical_input_always_yields_identical_samples():
    rng = random.Random(99)
    rows = [candidate(f"H{i}", rng.uniform(0.5, 11.5)) for i in range(5)]
    rows += [candidate(f"O{i}", rng.uniform(12.5, 30.0)) for i in range(5)]
    first = assembly_sets(compose(rows))
    for _ in range(20):
        assert assembly_sets(compose(list(reversed(rows)))) == first
