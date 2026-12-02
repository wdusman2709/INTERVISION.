from fastapi import APIRouter
from modules.health import capabilities
from config.settings import DATABASE_PATH

router = APIRouter(prefix="/v1/integrations", tags=["integrations"])

@router.get("/status")
def status():
    return [{"name": n, "ready": ok, "note": note} for n, ok, note in capabilities(DATABASE_PATH)]
