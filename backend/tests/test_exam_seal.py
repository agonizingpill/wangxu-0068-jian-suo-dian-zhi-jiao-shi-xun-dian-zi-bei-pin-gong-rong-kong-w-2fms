"""Unit tests for lecture registration and joint sealing with a fake DB."""
import pytest
from psycopg.types.json import Jsonb

from core.errors import DomainError
from domain import exam_seal

SPARES = [
    ("H-01", 1.0, True),
    ("H-02", 2.0, True),
    ("H-03", 3.0, True),
    ("H-04", 4.0, True),
    ("H-05", 11.5, True),
    ("H-06", 5.0, True),
    ("O-01", 12.5, True),
    ("O-02", 13.5, True),
    ("O-03", 20.0, True),
    ("O-04", 21.0, True),
]


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows


def _plain(value):
    """Fake PostgreSQL's jsonb round trip: Jsonb comes back as plain data."""
    return value.obj if isinstance(value, Jsonb) else value


class FakeConnection:
    def __init__(self, rail="RAIL-RED", stations=None):
        self.rail = rail
        self.sittings = []
        self.lectures = []
        self.candidates = [
            {"spare_code": code, "distance_sq": distance, "supports_load": load}
            for code, distance, load in (stations or SPARES)
        ]

    def execute(self, sql, params=()):
        query = " ".join(sql.split())
        if "pg_advisory_xact_lock" in query:
            return Cursor([])
        if "SELECT * FROM exam_sittings WHERE code=%s" in query:
            return Cursor([row for row in self.sittings if row["code"] == params[0]])
        if "SELECT * FROM exam_sittings WHERE rail_code=%s AND estimate_id=%s" in query:
            return Cursor(
                [
                    row
                    for row in self.sittings
                    if (row["rail_code"], row["estimate_id"]) == params
                ]
            )
        if "SELECT rail_code FROM rail_estimates" in query:
            return Cursor([{"rail_code": self.rail}])
        if "SELECT * FROM rail_estimates WHERE rail_code=%s AND id=%s" in query:
            return Cursor([{"rail_code": self.rail, "id": params[1], "candidates": self.candidates}])
        if "SELECT 1 FROM spare_stock" in query:
            return Cursor([{"x": 1}])
        if "FROM spare_stock" in query or "FROM trainer_rails" in query:
            return Cursor([{"code": params[0]}])
        if "SELECT spare_code FROM lectured_samples" in query:
            return Cursor(
                [
                    {"spare_code": row["spare_code"]}
                    for row in self.lectures
                    if row["rail_code"] == params[0]
                ]
            )
        if "SELECT papers FROM exam_sittings" in query:
            return Cursor([{"papers": row["papers"]} for row in self.sittings])
        if "SELECT * FROM lectured_samples" in query:
            return Cursor(
                [
                    row
                    for row in self.lectures
                    if (row["rail_code"], row["spare_code"]) == params
                ]
            )
        if query.startswith("INSERT INTO lectured_samples(rail_code, spare_code, recorded_by)"):
            row = dict(zip(("rail_code", "spare_code", "recorded_by"), params))
            self.lectures.append(row)
            return Cursor([row])
        if query.startswith("INSERT INTO exam_sittings"):
            fields = (
                "code",
                "rail_code",
                "estimate_id",
                "papers",
                "lectured",
                "critical_count",
                "imbalance",
                "sealed_by",
            )
            row = {key: _plain(value) for key, value in zip(fields, params)}
            self.sittings.append(row)
            return Cursor([row])
        raise AssertionError(f"unexpected query: {query}")

    def executemany(self, sql, rows):
        for params in rows:
            key = (params[0], params[1])
            if not any((row["rail_code"], row["spare_code"]) == key for row in self.lectures):
                self.lectures.append(
                    dict(
                        zip(
                            ("rail_code", "spare_code", "sitting_code", "recorded_by"),
                            params,
                        )
                    )
                )


@pytest.fixture
def conn():
    return FakeConnection()


def seal_body(**overrides):
    values = {"estimate_id": 1, "lectured": []}
    values.update(overrides)
    return exam_seal.SealInput(**values)


def test_lecture_and_seal_avoid_the_registered_samples(conn):
    exam_seal.record_lecture(conn, "RAIL-RED", "H-01", "operator")
    row = exam_seal.seal(conn, "SIT-1", seal_body(lectured=["H-02"]), "operator")
    codes = [item["spare_code"] for paper in row["papers"] for item in paper["items"]]
    assert "H-01" not in codes
    assert "H-02" not in codes
    assert len(set(codes)) == 4


def test_seal_replay_returns_the_same_papers(conn):
    first = exam_seal.seal(conn, "SIT-1", seal_body(lectured=["H-02"]), "operator")
    replay = exam_seal.seal(conn, "SIT-1", seal_body(lectured=["H-02"]), "operator")
    assert replay is first
    assert len(conn.sittings) == 1


def test_sealed_papers_cannot_change_their_four_samples(conn):
    exam_seal.seal(conn, "SIT-1", seal_body(lectured=["H-02"]), "operator")
    with pytest.raises(DomainError) as refused:
        exam_seal.seal(conn, "SIT-1", seal_body(lectured=[]), "operator")
    assert refused.value.status == 409


def test_the_same_estimate_cannot_be_sealed_twice(conn):
    exam_seal.seal(conn, "SIT-1", seal_body(lectured=["H-02"]), "operator")
    with pytest.raises(DomainError) as refused:
        exam_seal.seal(conn, "SIT-2", seal_body(lectured=[]), "operator")
    assert refused.value.status == 409
    assert len(conn.sittings) == 1


def test_lecturing_after_seal_refuses_a_sample_inside_the_papers(conn):
    row = exam_seal.seal(conn, "SIT-1", seal_body(lectured=["H-02"]), "operator")
    printed = row["papers"][0]["items"][0]["spare_code"]
    with pytest.raises(DomainError) as refused:
        exam_seal.record_lecture(conn, "RAIL-RED", printed, "operator")
    assert refused.value.status == 409


def test_short_supply_issues_no_papers_and_records_no_lecture():
    conn = FakeConnection()
    conn.candidates = [
        {"spare_code": "H-01", "distance_sq": 1.0, "supports_load": True},
        {"spare_code": "O-01", "distance_sq": 13.5, "supports_load": True},
    ]
    with pytest.raises(DomainError) as refused:
        exam_seal.seal(conn, "SIT-2", seal_body(lectured=["H-01"]), "operator")
    assert refused.value.status == 409
    assert conn.sittings == []
    assert conn.lectures == []


def test_unknown_lecture_is_refused(conn):
    conn.execute = _unknown_spare(conn.execute)
    with pytest.raises(DomainError):
        exam_seal.seal(conn, "SIT-2", seal_body(lectured=["ZZ-99"]), "operator")


def _unknown_spare(inner):
    def execute(sql, params=()):
        query = " ".join(sql.split())
        if "SELECT 1 FROM spare_stock" in query and params[0] == "ZZ-99":
            return Cursor([])
        return inner(sql, params)

    return execute
