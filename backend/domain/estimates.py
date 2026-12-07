"""Persist a signed-off cohort ranking snapshot for one rail lot."""
from psycopg.types.json import Jsonb
from core.errors import DomainError
from core.jobs import enqueue
from domain.assets import rail
from domain.hole_history import reference
from domain.metric import rank


def queue(conn,code):
    rail(conn,code)
    return enqueue(conn,"rank_spares",{"code":code})


def lookup(conn,code,ref):
    row=conn.execute("SELECT * FROM rail_estimates WHERE rail_code=%s AND id=%s",(code,ref)).fetchone()
    if not row:
        raise DomainError(404,"No compatibility snapshot for this rail")
    return row


def calculate(conn,code):
    target=rail(conn,code)
    samples,digest=reference(conn)
    inventory=conn.execute("SELECT s.* FROM spare_stock s LEFT JOIN stock_transfers t ON s.code=t.spare_code "
                           "WHERE t.spare_code IS NULL ORDER BY s.code").fetchall()
    candidates,metric=rank(target,inventory,samples)
    return conn.execute("INSERT INTO rail_estimates(rail_code,candidates,training_digest,covariance) VALUES (%s,%s,%s,%s) RETURNING *",
                        (code,Jsonb(candidates),digest,Jsonb(metric))).fetchone()
