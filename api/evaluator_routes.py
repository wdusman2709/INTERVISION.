from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from modules.rubrics import RUBRICS
from modules.evaluation_service import run_and_save
from config.settings import DATABASE_PATH

router = APIRouter(prefix="/v1", tags=["evaluator"])

class EvaluateRequest(BaseModel):
    owner_id: int
    prompt: str = Field(min_length=1, max_length=20000)
    response_text: str = Field(min_length=1, max_length=50000)
    evaluation_type: str = "general"
    reference_answer: str = ""

@router.get("/rubrics")
def rubrics():
    return {k: {"label": v["label"], "dimensions": v["dimensions"]} for k, v in RUBRICS.items()}

@router.post("/evaluate")
def evaluate(req: EvaluateRequest):
    if req.evaluation_type not in RUBRICS:
        raise HTTPException(status_code=422, detail=f"Unknown evaluation_type: {req.evaluation_type}")
    result, eid = run_and_save(DATABASE_PATH, {"id": req.owner_id}, prompt=req.prompt, response_text=req.response_text,
                               evaluation_type=req.evaluation_type, source_type="api", reference_answer=req.reference_answer)
    if eid is None:
        raise HTTPException(status_code=502, detail=result.get("error", "Evaluation failed"))
    return {"evaluation_id": eid, "result": result}
