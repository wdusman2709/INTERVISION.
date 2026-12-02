from fastapi import APIRouter
from config.settings import DATABASE_PATH
from modules.assessments import list_assessments

router = APIRouter(prefix="/v1/assessments", tags=["assessments"])

@router.get("")
def assessments(owner_id: int):
    return list_assessments(DATABASE_PATH, owner_id)
