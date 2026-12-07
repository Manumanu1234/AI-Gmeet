from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.sql import func

from .dbengine import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    google_id = Column(String(255), unique=True, index=True, nullable=False)
    email = Column(String(320), unique=True, index=True, nullable=False)
    email_verified = Column(Boolean, nullable=False, default=False)
    google_login = Column(Boolean, nullable=False, default=True)
    name = Column(String(255), nullable=False)
    profile_picture = Column(String(2048), nullable=True)
