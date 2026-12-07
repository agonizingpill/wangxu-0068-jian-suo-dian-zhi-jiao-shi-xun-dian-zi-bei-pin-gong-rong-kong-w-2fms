"""Expose actual spare intake and intended rail pairing."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.intakes import IntakeInput,intake,propose
router=APIRouter(tags=["Proposal intake"])


@router.post("/rails/{code}/intakes",status_code=201)
def register(code:str,body:IntakeInput,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return propose(conn,code,body,actor["username"])


@router.get("/intakes/{code}")
def entry(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return intake(conn,code)
