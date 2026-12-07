"""Blind-exam assembly preview, lecture registration and joint seal."""
from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain.estimates import lookup
from domain.exam_seal import (
    LectureInput,
    SealInput,
    lecture_list,
    paper_samples,
    record_lecture,
    seal,
    sitting,
)
from domain.paper_assembly import compose

router = APIRouter(tags=["Blind exam"])


@router.get("/rails/{code}/papers/{ref}")
def preview(code: str, ref: int, _actor=Depends(allow())):
    with transaction() as conn:
        candidates = lookup(conn, code, ref)["candidates"]
        excluded = set(lecture_list(conn, code)) | paper_samples(conn, code)
        return {"assembly": compose(candidates, excluded)}


@router.post("/rails/{code}/lectures", status_code=201)
def register_lecture(code: str, body: LectureInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return record_lecture(conn, code, body.spare_code, actor["username"])


@router.post("/sittings/{code}/seal", status_code=201)
def seal_papers(code: str, body: SealInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return seal(conn, code, body, actor["username"])


@router.get("/sittings/{code}")
def sealed(code: str, _actor=Depends(allow())):
    with transaction() as conn:
        return sitting(conn, code)
