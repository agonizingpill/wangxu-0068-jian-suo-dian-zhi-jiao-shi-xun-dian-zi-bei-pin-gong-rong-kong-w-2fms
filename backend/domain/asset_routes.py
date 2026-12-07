"""Expose reference rails and identifiable spare modules."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.assets import RailInput,SpareInput,add_rail,add_spare,rail,spare
router=APIRouter(tags=["Rack and spare inventory"])


@router.post("/rails",status_code=201)
def register_rail(body:RailInput,_actor=Depends(allow("admin"))):
    with transaction() as conn:
        return add_rail(conn,body)


@router.get("/rails/{code}")
def spec(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return rail(conn,code)


@router.post("/spares",status_code=201)
def stock(body:SpareInput,_actor=Depends(allow("admin"))):
    with transaction() as conn:
        return add_spare(conn,body)


@router.get("/spares/{code}")
def donor(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return spare(conn,code)
