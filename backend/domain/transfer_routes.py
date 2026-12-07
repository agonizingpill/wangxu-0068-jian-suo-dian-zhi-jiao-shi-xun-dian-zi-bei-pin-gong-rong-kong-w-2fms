"""Expose load test proof and serialized stock transfer handover."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.bench_checks import CheckInput,record,witness
from domain.transfers import TransferInput,sign,transfer
router=APIRouter(tags=["Workshop handover"])


@router.post("/intakes/{code}/fit-check",status_code=201)
def fit(code:str,body:CheckInput,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return record(conn,code,body,actor["username"])


@router.get("/intakes/{code}/fit-check")
def evidence(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return witness(conn,code)


@router.post("/intakes/{code}/transfer",status_code=201)
def approve(code:str,body:TransferInput,actor=Depends(allow("admin"))):
    with transaction() as conn:
        return sign(conn,code,body,actor["username"])


@router.get("/transfers/{code}")
def archived(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return transfer(conn,code)
