"""Witness controlled physical trial fit and load for the exact reserved spare."""
from pydantic import BaseModel,Field
from core.errors import DomainError
from domain.assets import Ref,rail
from domain.intakes import intake,stock_available


class CheckInput(BaseModel):
    code:Ref
    installed_serial:Ref
    trial_mounted:bool
    powered_witness:bool
    measured_load:float=Field(ge=.1,le=40)
    adapter_ref:Ref|None=None


def witness(conn,code):
    found=conn.execute("SELECT * FROM actual_fit_checks WHERE intake_code=%s",(code,)).fetchone()
    if not found:
        raise DomainError(409,"Physical supervised fit and measured load proof are required")
    return found


def record(conn,code,body,actor):
    ticket=intake(conn,code,lock=True)
    stock=stock_available(conn,ticket["spare_code"])
    rack=rail(conn,ticket["rail_code"])
    if body.installed_serial!=stock["code"] or not body.powered_witness:
        raise DomainError(409,"A supervised load witness must refer to the exact spare")
    if not rack["expected_load"]*.9<=body.measured_load<=stock["rated_load"]:
        raise DomainError(409,"Actual witnessed load falls outside the proposed capacity")
    if stock["original_revision"]!=rack["revision"] and (not body.trial_mounted or not body.adapter_ref):
        raise DomainError(409,"Mixed rack generations require actual mounted and adapter evidence")
    return conn.execute("INSERT INTO actual_fit_checks(code,intake_code,installed_serial,trial_mounted,powered_witness,"
                        "measured_load,adapter_ref,recorded_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                        (body.code,code,body.installed_serial,body.trial_mounted,body.powered_witness,body.measured_load,
                         body.adapter_ref,actor)).fetchone()
