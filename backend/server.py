import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

load_dotenv()

from src.auth_module.auth_router import router as auth_router
from src.ai_module.ai_router import router as ai_router
from src.auth_module.auth_service import get_secret_key
from src.db import AfterInterview
from src.db.dbengine import engine
from src.hr_module.hr_router import router as hr_router
from src.hr_module.interview_scheduler import start_interview_scheduler, stop_interview_scheduler


@asynccontextmanager
async def lifespan(_: FastAPI):
    AfterInterview.__table__.create(bind=engine, checkfirst=True)
    start_interview_scheduler()
    try:
        yield
    finally:
        await stop_interview_scheduler()


app = FastAPI(
    title="Meetora",
    description="INTERVIEW Meetora API",
    version="0.1.0",
    lifespan=lifespan,
)

allowed_origins = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://localhost:8000",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)
app.add_middleware(
    SessionMiddleware,
    secret_key=get_secret_key(),
    session_cookie="oauth_session",
    same_site="lax",
)
app.include_router(auth_router)
app.include_router(hr_router)
app.include_router(ai_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=int(os.getenv("PORT", "8000")), reload=True)