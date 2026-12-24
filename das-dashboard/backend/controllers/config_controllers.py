from typing import Any, Optional

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from services_init import CONFIG_SERVICES, WEB_CONFIG

router = APIRouter(prefix="/config", tags=["Configuration"])


class ContextMappingBody(BaseModel):
    content: Optional[str] = None
    path: Optional[str] = None


@router.post("/save")
async def save_config(flat_config: dict[str, dict[str, Any] | None]):
    result = await CONFIG_SERVICES.save_config(flat_config)

    return JSONResponse(status_code=200, content=result)


@router.post("/load")
async def load_config(nested_config: dict[str, Any]):
    flat = await CONFIG_SERVICES.load_config(nested_config)

    return JSONResponse(
        status_code=200,
        content={"content": flat},
    )


@router.post("/adapter/context-mapping")
async def save_context_mapping(body: ContextMappingBody):
    result = await CONFIG_SERVICES.save_context_mapping(body.content, body.path)

    return JSONResponse(status_code=200, content=result)


@router.get("")
async def get_config():
    return JSONResponse(
        status_code=200,
        content={
            "content": WEB_CONFIG.require_service_hosts()
        },
    )


@router.get("/defaults")
async def get_config_defaults(factory: bool = False):
    return JSONResponse(
        status_code=200,
        content=CONFIG_SERVICES.get_config_defaults(factory=factory),
    )
