from fastapi import APIRouter
from config.settings import DATABASE_PATH
from modules.evaluation_repository import list_evaluations

router = APIRouter(prefix="/v1/reports", tags=["reports"])

@router.get("/evaluations")
def evaluations(owner_id: int, limit: int = 100):
    rows = list_evaluations(DATABASE_PATH, owner_id=owner_id, limit=limit)
    return [{k: r[k] for k in ("id", "created_at", "evaluation_type", "source_type", "overall_score")} for r in rows]
