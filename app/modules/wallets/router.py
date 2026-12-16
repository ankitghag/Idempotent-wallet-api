from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.modules.wallets import service
from app.modules.wallets.schemas import WalletCreate, WalletRead

router = APIRouter(prefix="/wallets", tags=["wallets"])

#payload parameter
# Reads the incoming JSON request body.
# Validates it against the WalletCreate Pydantic model.
# Converts it into a WalletCreate object.
# Passes that object as payload to the function.
@router.post("", response_model=WalletRead, status_code=status.HTTP_201_CREATED)
async def create_wallet(
    payload: WalletCreate,
    session: AsyncSession = Depends(get_session),
) -> WalletRead:

    return await service.create_wallet(session, payload)


@router.get("/{wallet_id}", response_model=WalletRead)
async def get_wallet(
    wallet_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> WalletRead:
    wallet = await service.get_wallet(session, wallet_id)
    if wallet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found")
    return wallet
