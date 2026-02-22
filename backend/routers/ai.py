from fastapi import APIRouter, Depends

from routers.auth import get_current_user
from services.ai_runtime_service import AIRuntimeService

router = APIRouter(prefix="/ai", tags=["AI Runtime"])


@router.get("/status")
def status(user=Depends(get_current_user)):
    del user
    return AIRuntimeService.status()


@router.post("/engine/start")
def start_engine(user=Depends(get_current_user)):
    del user
    return AIRuntimeService.start_engine()


@router.post("/engine/stop")
def stop_engine(user=Depends(get_current_user)):
    del user
    return AIRuntimeService.stop_engine()


@router.post("/training/start")
def start_training(quick: bool = False, user=Depends(get_current_user)):
    del user
    return AIRuntimeService.start_training(quick=quick)


@router.post("/training/stop")
def stop_training(user=Depends(get_current_user)):
    del user
    return AIRuntimeService.stop_training()

