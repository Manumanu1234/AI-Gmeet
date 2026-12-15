import os
import logging
from datetime import timedelta

from authlib.integrations.base_client.errors import OAuthError
from authlib.integrations.starlette_client import OAuth
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from pydanticmodels import (
    AuthConfigResponse,
    LogoutResponse,
    ProfileResponse,
    UserProfile,
)
from src.auth_module.auth_service import ACCESS_TOKEN_EXPIRE_MINUTES, AuthService
from src.auth_module.google_mail import encrypt_refresh_token
from src.auth_module.user_service import UserService
from src.db import User
from src.db.dbengine import get_db

load_dotenv()
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])
oauth = OAuth()
oauth.register(
    name="google",
    client_id=os.getenv("CLIENT_ID"),
    client_secret=os.getenv("CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile https://www.googleapis.com/auth/gmail.send"},
)


def _google_login_enabled() -> bool:
    return bool(os.getenv("CLIENT_ID") and os.getenv("CLIENT_SECRET"))


def _profile(user: User) -> UserProfile:
    return UserProfile.model_validate(user)


@router.get("/config", response_model=AuthConfigResponse)
def auth_config() -> AuthConfigResponse:
    return {"google_login_enabled": _google_login_enabled()}


@router.get("/login", name="auth_login")
async def login(request: Request):
    if not _google_login_enabled():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth is not configured. Set CLIENT_ID and CLIENT_SECRET.",
        )
    redirect_uri = request.url_for("auth_callback")
    return await oauth.google.authorize_redirect(
        request,
        redirect_uri,
        access_type="offline",
        prompt="consent",
        include_granted_scopes="true",
    )


@router.get("/callback", name="auth_callback")
async def auth_callback(
    request: Request,
    db: Session = Depends(get_db),
):
    try:
        token = await oauth.google.authorize_access_token(request)
    except OAuthError as error:
        logger.warning("Google OAuth callback failed: %s", error.error)
        frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
        return RedirectResponse(
            url=f"{frontend_url}/?auth_error=google_login_failed",
            status_code=status.HTTP_303_SEE_OTHER,
        )
    user_info = token.get("userinfo")
    if not isinstance(user_info, dict):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google did not return a user profile.")

    email = user_info.get("email")
    google_id = user_info.get("sub")
    name = user_info.get("name")
    if (
        not isinstance(google_id, str)
        or not google_id
        or not isinstance(email, str)
        or not email
        or not isinstance(name, str)
        or not name
        or user_info.get("email_verified") is not True
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="A verified Google account is required.")

    try:
        refresh_token = token.get("refresh_token")
        user = UserService(db).save_google_user(
            {
                "google_id": google_id,
                "email": email,
                "email_verified": True,
                "name": name,
                "profile_picture": user_info.get("picture"),
                "google_refresh_token": encrypt_refresh_token(refresh_token) if isinstance(refresh_token, str) else None,
            }
        )
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except IntegrityError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Could not create this account.") from error

    access_token = AuthService(db).create_access_token(
        {"google_id": user.google_id},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    response = RedirectResponse(url=frontend_url, status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    return response


@router.post("/logout", response_model=LogoutResponse)
def logout(response: Response) -> LogoutResponse:
    response.delete_cookie(
        key="access_token",
        path="/",
        secure=False,
        httponly=True,
        samesite="lax",
    )
    return LogoutResponse(status="success")


@router.get("/profile", response_model=ProfileResponse)
def profile(
    request: Request,
    auth_service: AuthService = Depends(AuthService),
) -> ProfileResponse:
    return ProfileResponse(
        profile="success",
        user=_profile(auth_service.get_current_user(request)),
    )