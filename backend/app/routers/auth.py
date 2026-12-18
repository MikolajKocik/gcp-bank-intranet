from fastapi import APIRouter, status
from fastapi.exceptions import HTTPException
from fastapi.responses import RedirectResponse

from app.core.config import get_settings
from app.core.google_auth import exchange_code_for_token, get_auth_url

router = APIRouter(prefix="/auth", tags=["intranet"])

@router.get("/login") 
def login() -> RedirectResponse:
    try:
        url = get_auth_url(get_settings())
        return RedirectResponse(url=url)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc) 
        ) from exc


@router.get("/callback")
def auth_callback(code: str, state: str) -> dict[str, str]:
    try: 
        exchange_code_for_token(code, state, get_settings())
        return {"status": "authenticated"}
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        ) from exc