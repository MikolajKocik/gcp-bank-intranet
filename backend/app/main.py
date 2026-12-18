from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.auth import router as auth_router
from app.routers.intranet import router as intranet_router

app = FastAPI(
    title="Bank Employee Intranet API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(intranet_router)
app.include_router(auth_router)

@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}