from fastapi import APIRouter


router = APIRouter()

@router.get("/ai_router_check")
async def get_ai_response():
    print("Received request for AI response")
    return {"message": "AI response endpoint is working!"}

