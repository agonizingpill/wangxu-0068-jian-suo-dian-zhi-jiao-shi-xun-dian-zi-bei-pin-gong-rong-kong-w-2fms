"""Mount item geometry, metric snapshots and signed supervised transfer."""
from fastapi import APIRouter
from domain import asset_routes, estimate_routes, exam_routes, intake_routes, transfer_routes
router=APIRouter()
for section in (asset_routes, estimate_routes, intake_routes, transfer_routes, exam_routes):
    router.include_router(section.router)
