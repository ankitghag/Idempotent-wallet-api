from fastapi import APIRouter

from app.modules.wallets.router import router as wallets_router
from app.modules.transfers.router import router as transfers_router

api_router = APIRouter()
api_router.include_router(wallets_router)
api_router.include_router(transfers_router)
