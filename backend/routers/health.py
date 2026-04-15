from fastapi import APIRouter

from services import monitor_service

router = APIRouter(tags=["health"])


@router.get("/system")
async def health_system():
    return monitor_service.system_health()


@router.get("/nodes")
async def health_nodes():
    return {"nodes": monitor_service.node_status()}


@router.get("/storage")
async def health_storage():
    return monitor_service.storage_snapshot()
