import hmac
from os import getenv
from fastapi import Header, HTTPException

def require_api_token(authorization: str | None = Header(default=None)):
    """Service-level bearer token. The API stays disabled (503) until INTERVISION_API_TOKEN is set.
    Callers holding the token are operators: they pass owner_id explicitly."""
    token = getenv("INTERVISION_API_TOKEN")
    if not token or len(token) < 32:
        raise HTTPException(status_code=503, detail="API authentication is not configured securely")
    if not authorization or not hmac.compare_digest(authorization, f"Bearer {token}"):
        raise HTTPException(status_code=401, detail="Invalid API token")
    return True
