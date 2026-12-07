"""Register lecture samples and seal two blind-exam papers for one sitting.

Lectures for a sitting and the seal of its two papers can be submitted as one
atomic call, or a lecture can be registered on its own before sealing.  Both
papers avoid every sample registered as lectured for the rail.  Once a paper is
sealed, registering a lecture for a sample that sits inside it is refused, so a
sealed paper item can never reach the blackboard.

A sitting is issued only when both papers can be built; otherwise neither paper
is issued and its lectures are not recorded either.  Sealing is idempotent per
shared estimate: replaying the identical request returns the stored papers
instead of choosing again, so a retry never swaps the four samples.
"""
from pydantic import BaseModel, Field
from psycopg.types.json import Jsonb

from core.errors import DomainError
from domain.assets import Ref, rail
from domain.estimates import lookup
from domain.paper_assembly import compose

LECTURE_IN_PAPER = "Papers are already sealed; this sample cannot be lectured"
SEALED_CHANGED = "Sealed sitting cannot change its samples or lecture list"
SHORT_PAPERS = "Two complete papers cannot be assembled for this sitting"
DUPLICATE_LECTURE = "A lectured sample may only be listed once"
UNKNOWN_SAMPLE = "Lectured samples must be recorded spare stock"
ESTIMATE_SEALED = "This shared estimate is already sealed as sitting {code}"


def locked(conn, rail_code: str) -> None:
    """Serialise lecture registration and sealing per rail for one transaction."""
    conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"exam:{rail_code}",))


def lecture_list(conn, rail_code: str) -> list[str]:
    rows = conn.execute(
        "SELECT spare_code FROM lectured_samples WHERE rail_code=%s ORDER BY spare_code",
        (rail_code,),
    ).fetchall()
    return [row["spare_code"] for row in rows]


def paper_samples(conn, rail_code: str) -> set[str]:
    """Samples already printed inside sealed papers for this rail."""
    found: set[str] = set()
    rows = conn.execute(
        "SELECT papers FROM exam_sittings WHERE rail_code=%s", (rail_code,)
    ).fetchall()
    for row in rows:
        for paper in row["papers"]:
            for item in paper["items"]:
                found.add(item["spare_code"])
    return found


def _sample_exists(conn, sample: str) -> bool:
    return conn.execute("SELECT 1 FROM spare_stock WHERE code=%s", (sample,)).fetchone() is not None


def _reject_if_in_papers(conn, rail_code: str, samples: list[str]) -> None:
    if paper_samples(conn, rail_code).intersection(samples):
        raise DomainError(409, LECTURE_IN_PAPER)


class LectureInput(BaseModel):
    spare_code: Ref


class SealInput(BaseModel):
    """One sitting sealed under the code in the request path."""

    estimate_id: int = Field(gt=0)
    lectured: list[Ref] = Field(default_factory=list)


def record_lecture(conn, rail_code: str, sample: str, actor: str):
    locked(conn, rail_code)
    rail(conn, rail_code)
    if not _sample_exists(conn, sample):
        raise DomainError(409, UNKNOWN_SAMPLE)
    _reject_if_in_papers(conn, rail_code, [sample])
    row = conn.execute(
        "SELECT * FROM lectured_samples WHERE rail_code=%s AND spare_code=%s",
        (rail_code, sample),
    ).fetchone()
    if row:
        return row
    return conn.execute(
        "INSERT INTO lectured_samples(rail_code, spare_code, recorded_by) VALUES (%s,%s,%s) "
        "RETURNING *",
        (rail_code, sample, actor),
    ).fetchone()


def sitting(conn, code: str):
    row = conn.execute("SELECT * FROM exam_sittings WHERE code=%s", (code,)).fetchone()
    if not row:
        raise DomainError(404, "Sealed exam sitting not found")
    return row


def _rail_of_estimate(conn, estimate_id: int) -> str:
    row = conn.execute(
        "SELECT rail_code FROM rail_estimates WHERE id=%s", (estimate_id,)
    ).fetchone()
    if not row:
        raise DomainError(404, "No compatibility snapshot for this estimate")
    return row["rail_code"]


def _replay_or_refuse(conn, existing, rail_code, requested, estimate_id):
    if (
        existing["rail_code"] != rail_code
        or existing["estimate_id"] != estimate_id
        or list(existing["lectured"]) != requested
    ):
        _reject_if_in_papers(conn, rail_code, requested)
        raise DomainError(409, SEALED_CHANGED)
    return existing


def seal(conn, code, body: SealInput, actor: str):
    """Seal both papers of one sitting and record this submission's lectures."""
    requested = sorted(body.lectured)
    if len(set(requested)) != len(requested):
        raise DomainError(422, DUPLICATE_LECTURE)

    rail_code = _rail_of_estimate(conn, body.estimate_id)
    locked(conn, rail_code)
    rail(conn, rail_code)

    existing = conn.execute("SELECT * FROM exam_sittings WHERE code=%s", (code,)).fetchone()
    if existing:
        return _replay_or_refuse(conn, existing, rail_code, requested, body.estimate_id)

    prior = conn.execute(
        "SELECT * FROM exam_sittings WHERE rail_code=%s AND estimate_id=%s",
        (rail_code, body.estimate_id),
    ).fetchone()
    if prior:
        _reject_if_in_papers(conn, rail_code, requested)
        raise DomainError(409, ESTIMATE_SEALED.format(code=prior["code"]))

    _reject_if_in_papers(conn, rail_code, requested)
    for sample in requested:
        if not _sample_exists(conn, sample):
            raise DomainError(409, UNKNOWN_SAMPLE)

    candidates = lookup(conn, rail_code, body.estimate_id)["candidates"]
    excluded = set(lecture_list(conn, rail_code)) | set(requested)
    paper = compose(candidates, excluded)
    if paper is None:
        raise DomainError(409, SHORT_PAPERS)

    row = conn.execute(
        "INSERT INTO exam_sittings(code, rail_code, estimate_id, papers, lectured, critical_count, "
        "imbalance, sealed_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
        (
            code,
            rail_code,
            body.estimate_id,
            Jsonb(paper["papers"]),
            Jsonb(requested),
            paper["critical_count"],
            paper["imbalance"],
            actor,
        ),
    ).fetchone()
    conn.executemany(
        "INSERT INTO lectured_samples(rail_code, spare_code, sitting_code, recorded_by) "
        "VALUES (%s,%s,%s,%s) ON CONFLICT (rail_code, spare_code) DO NOTHING",
        [(rail_code, sample, code, actor) for sample in requested],
    )
    return row
