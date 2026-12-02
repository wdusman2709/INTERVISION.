from fastapi import APIRouter
from config.settings import DATABASE_PATH
from modules.evaluation_repository import list_evaluations
from modules.analytics import summarize_scores, skill_axes

router = APIRouter(prefix="/v1/analytics", tags=["analytics"])

@router.get("/summary")
def summary(owner_id: int):
    rows = list_evaluations(DATABASE_PATH, owner_id=owner_id, limit=500)
    return {"summary": summarize_scores(rows), "skills": skill_axes(rows)}
