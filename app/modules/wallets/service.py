from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.wallets.models import Wallet
from app.modules.wallets.schemas import WalletCreate


async def create_wallet(session: AsyncSession, data: WalletCreate) -> Wallet:
    wallet = Wallet(owner_id=data.owner_id, currency=data.currency)
    session.add(wallet)
    await session.commit()
    await session.refresh(wallet)
    return wallet


async def get_wallet(session: AsyncSession, wallet_id: UUID) -> Wallet | None:
    result = await session.execute(select(Wallet).where(Wallet.id == wallet_id))
    return result.scalar_one_or_none()
