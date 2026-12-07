"""Check independent bench supervision before removing one serial from stock."""
from pydantic import BaseModel
from psycopg.types.json import Jsonb
from core.errors import DomainError
from domain.assets import Ref
from domain.bench_checks import witness
from domain.intakes import intake,stock_available


class TransferInput(BaseModel):
    code:Ref


def transfer(conn,code):
    found=conn.execute("SELECT * FROM stock_transfers WHERE code=%s",(code,)).fetchone()
    if not found:
        raise DomainError(404,"Stock transfer not found")
    return found


def sign(conn,code,body,actor):
    ticket=intake(conn,code,lock=True)
    stock_available(conn,ticket["spare_code"])
    evidence=witness(conn,code)
    if actor==evidence["recorded_by"]:
        raise DomainError(409,"Separately witnessed bench and approval are required")
    verified={key:evidence[key] for key in ("installed_serial","trial_mounted","powered_witness","measured_load","adapter_ref")}
    return conn.execute("INSERT INTO stock_transfers(code,intake_code,spare_code,rail_code,witness_code,approved_by,proof) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                        (body.code,code,ticket["spare_code"],ticket["rail_code"],evidence["code"],actor,Jsonb(verified))).fetchone()
