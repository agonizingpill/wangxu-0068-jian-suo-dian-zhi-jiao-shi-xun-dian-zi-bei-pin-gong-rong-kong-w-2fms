"""Maintain physical mounting geometry and donor revision for both stocks."""
from enum import StrEnum
from typing import Annotated
from pydantic import BaseModel,Field,StringConstraints
from core.errors import DomainError
Ref=Annotated[str,StringConstraints(strip_whitespace=True,pattern=r"^[A-Z0-9-]{3,34}$")]


class Revision(StrEnum):
    CLASSIC="classic"
    REVISED="revised"


class Geometry(BaseModel):
    code:Ref
    mounting_pitch:float=Field(ge=5,le=250)
    hole_offset:float=Field(ge=-30,le=30)
    depth_mm:float=Field(ge=1,le=80)


class RailInput(Geometry):
    revision:Revision
    expected_load:float=Field(ge=1,le=40)


class SpareInput(Geometry):
    original_revision:Revision
    rated_load:float=Field(ge=1,le=40)


def rail(conn,code):
    row=conn.execute("SELECT * FROM trainer_rails WHERE code=%s",(code,)).fetchone()
    if not row:
        raise DomainError(404,"Training rack rail not found")
    return row


def spare(conn,code,*,lock=False):
    query="SELECT * FROM spare_stock WHERE code=%s"
    row=conn.execute(query+(" FOR UPDATE" if lock else ""),(code,)).fetchone()
    if not row:
        raise DomainError(404,"Electronic spare not found")
    return row


def add_rail(conn,body):
    return conn.execute("INSERT INTO trainer_rails VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
                        (body.code,body.revision.value,body.mounting_pitch,body.hole_offset,body.depth_mm,body.expected_load)).fetchone()


def add_spare(conn,body):
    return conn.execute("INSERT INTO spare_stock VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
                        (body.code,body.original_revision.value,body.mounting_pitch,body.hole_offset,body.depth_mm,body.rated_load)).fetchone()
