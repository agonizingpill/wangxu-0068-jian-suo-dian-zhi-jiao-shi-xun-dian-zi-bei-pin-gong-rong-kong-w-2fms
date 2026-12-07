"""Propose exclusive spare handoff from a compatible ranked candidate."""
from pydantic import BaseModel,Field
from core.errors import DomainError
from domain.assets import Ref,rail,spare
from domain.estimates import lookup


class IntakeInput(BaseModel):
    code:Ref
    spare_code:Ref
    estimate_id:int=Field(gt=0)


def intake(conn,code,*,lock=False):
    query="SELECT * FROM fitting_intakes WHERE code=%s"
    row=conn.execute(query+(" FOR UPDATE" if lock else ""),(code,)).fetchone()
    if not row:
        raise DomainError(404,"Workshop fitting request not found")
    return row


def stock_available(conn,code):
    found=spare(conn,code,lock=True)
    if conn.execute("SELECT 1 FROM stock_transfers WHERE spare_code=%s",(code,)).fetchone():
        raise DomainError(409,"Spare has already been handed over")
    return found


def propose(conn,code,body,actor):
    rail(conn,code)
    stock_available(conn,body.spare_code)
    ranked=lookup(conn,code,body.estimate_id)
    candidate=next((row for row in ranked["candidates"] if row["spare_code"]==body.spare_code),None)
    if not candidate or not candidate["geometry_fit"] or not candidate["supports_load"]:
        raise DomainError(409,"Panel is outside the hole geometry or rated load allowance")
    return conn.execute("INSERT INTO fitting_intakes VALUES (%s,%s,%s,%s,%s) RETURNING *",
                        (body.code,code,body.spare_code,body.estimate_id,actor)).fetchone()
