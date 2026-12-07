"""Curate approved residuals from actual bench fits."""
from hashlib import sha256
import json
from pydantic import BaseModel,Field
from core.errors import DomainError
from domain.assets import Ref


class HoleExample(BaseModel):
    code:Ref
    pitch_error:float=Field(ge=-3,le=3)
    offset_error:float=Field(ge=-3,le=3)
    depth_error:float=Field(ge=-5,le=5)


def record(conn,body):
    return conn.execute("INSERT INTO accepted_hole_examples VALUES (%s,%s,%s,%s) RETURNING *",
                        (body.code,body.pitch_error,body.offset_error,body.depth_error)).fetchone()


def reference(conn):
    rows=conn.execute("SELECT * FROM accepted_hole_examples ORDER BY code").fetchall()
    if len(rows)<15:
        raise DomainError(409,"Fifteen approved hole-fit examples are required")
    return rows,sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
