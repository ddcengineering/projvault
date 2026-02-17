import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from projvault.api.router import api_router
from projvault.config import settings

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)

app = FastAPI(title="ProjVault", version="0.1.0", description="Mechanical Engineering Project Intelligence System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
