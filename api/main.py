try:
    from fastapi import FastAPI, Depends
except ImportError as exc:
    raise RuntimeError("Install optional API dependencies with: pip install -r requirements-api.txt") from exc
from api.auth import require_api_token
from api import evaluator_routes, assessment_routes, analytics_routes, report_routes, integration_routes
from database.seed import initialize_all

app = FastAPI(title="INTERVISION API", version="1.1.0")

@app.on_event("startup")
def _startup():
    initialize_all()

@app.get("/health")
def health():
    return {"status": "ok", "service": "intervision-api"}

for module in (evaluator_routes, assessment_routes, analytics_routes, report_routes, integration_routes):
    app.include_router(module.router, dependencies=[Depends(require_api_token)])
