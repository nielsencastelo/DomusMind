from fastapi import APIRouter, Depends

from app.api.v1.alerts import router as alerts_router
from app.api.v1.auth import router as auth_router
from app.api.v1.chat import router as chat_router
from app.api.v1.config import router as config_router
from app.api.v1.devices import router as devices_router
from app.api.v1.events import router as events_router
from app.api.v1.facts import router as facts_router
from app.api.v1.health import router as health_router
from app.api.v1.llm import router as llm_router
from app.api.v1.memory import router as memory_router
from app.api.v1.proposals import router as proposals_router
from app.api.v1.vision import router as vision_router
from app.core.auth import gate

api_router = APIRouter(prefix="/api/v1")

# These check the caller themselves, whatever AUTH_REQUIRED says.
api_router.include_router(auth_router)
for _router in (events_router, facts_router, proposals_router, alerts_router):
    api_router.include_router(_router)
# Public, but without details when access is required.
api_router.include_router(health_router)
for _router in (chat_router, vision_router, devices_router, memory_router, config_router, llm_router):
    api_router.include_router(_router, dependencies=[Depends(gate)])
