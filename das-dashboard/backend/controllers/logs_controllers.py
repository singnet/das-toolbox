from fastapi import APIRouter, WebSocket

from services_init import LOGS_SERVICES

router = APIRouter(prefix="/dashboard/services/logs", tags=["Logs"])

@router.websocket("/")
async def stream_service_logs(
    websocket: WebSocket,
    target_ip: str,
    service_name: str,
):
    await websocket.accept()
    await LOGS_SERVICES.stream_service_logs(websocket, target_ip, service_name)
