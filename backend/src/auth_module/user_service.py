from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from src.db import User
class UserService:
    def __init__(self, db: Session):
        self.db = db

    def check_user_google_by_id(self, google_auth_id: str) -> User | None:
        return self.db.query(User).filter(User.google_id == google_auth_id).first()

    def get_user_by_email(self, email: str) -> User | None:
        return self.db.query(User).filter(User.email == email).first()

    def save_google_user(self, user_details: dict[str, object]) -> User:
        google_id = str(user_details["google_id"])
        email = str(user_details["email"])
        refresh_token = user_details.get("google_refresh_token")
        user = self.check_user_google_by_id(google_id)
        if user is None:
            existing_email = self.get_user_by_email(email)
            if existing_email is not None:
                raise ValueError("This email is already linked to another account.")
            user = User(
                google_id=google_id,
                email=email,
                email_verified=bool(user_details["email_verified"]),
                name=str(user_details["name"]),
                profile_picture=str(user_details["profile_picture"]) if user_details.get("profile_picture") else None,
                google_refresh_token=str(refresh_token) if refresh_token else None,
            )
            self.db.add(user)
        else:
            user.email = email
            user.email_verified = bool(user_details["email_verified"])
            user.name = str(user_details["name"])
            user.profile_picture = (
                str(user_details["profile_picture"]) if user_details.get("profile_picture") else None
            )
            if refresh_token:
                user.google_refresh_token = str(refresh_token)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(user)
        return user