import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Request, status
from jwt.exceptions import InvalidTokenError
from sqlalchemy.orm import Session

from src.auth_module.user_service import UserService
from src.db import User
from src.db.dbengine import get_db

ACCESS_TOKEN_EXPIRE_MINUTES = 30


def get_secret_key() -> str:
    secret_key = os.getenv("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEY is not set; configure it in the backend environment.")
    return secret_key


class AuthService:
    def __init__(self, db: Session = Depends(get_db)):
        self.db = db
        self.db_services = UserService(db)

    def create_access_token(self, data: dict, expires_delta: timedelta | None = None) -> str:
        expires_at = datetime.now(timezone.utc) + (
            expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        payload = {**data, "exp": expires_at}
        return jwt.encode(payload, get_secret_key(), algorithm="HS256")

    def get_user_from_token(self, token: str | None) -> User:
        if not token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

        try:
            payload = jwt.decode(token, get_secret_key(), algorithms=["HS256"])
        except InvalidTokenError as error:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token",
            ) from error

        google_id = payload.get("google_id")
        if not isinstance(google_id, str) or not google_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token")

        user = self.db_services.check_user_google_by_id(google_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        return user

    def get_current_user(self, request: Request) -> User:
        return self.get_user_from_token(request.cookies.get("access_token"))