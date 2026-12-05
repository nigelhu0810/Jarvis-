from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
def health_check():
    return {"service" : "JARVIS",
            "status"  : "online",
            "version"  : "0.0.1"}