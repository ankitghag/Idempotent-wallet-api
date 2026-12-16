from decimal import Decimal
import hashlib
import json
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.transfers.models import Transfer
from app.modules.transfers.schemas import TransferCreate, TransferRead
from app.modules.wallets.models import Wallet


def generate_request_fingerprint(data: TransferCreate) -> str:
    """Hash the canonical transfer inputs, excluding the idempotency key."""
    canonical_request = {
        "amount": format(data.amount.quantize(Decimal("0.0001")), ".4f"),
        "destination_wallet_id": str(data.destination_wallet_id),
        "source_wallet_id": str(data.source_wallet_id),
    }
    encoded = json.dumps(canonical_request, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


async def create_transfer(
    session: AsyncSession, data: TransferCreate, idempotency_key: str
) -> tuple[dict, bool]:
    """Return the stored body and whether this request created the transfer."""
    fingerprint = generate_request_fingerprint(data)
    async with session.begin():
        reservation = await session.execute(
            insert(Transfer)
            .values(
                source_wallet_id=data.source_wallet_id,
                destination_wallet_id=data.destination_wallet_id,
                amount=data.amount,
                currency="",  # Set from the wallets before the transaction commits.
                idempotency_key=idempotency_key,
                request_fingerprint=fingerprint,
                status="pending",
            )
            .on_conflict_do_nothing(index_elements=[Transfer.idempotency_key])
            .returning(Transfer.id)
        )
        transfer_id = reservation.scalar_one_or_none()
        if transfer_id is None:
            result = await session.execute(
                select(Transfer.request_fingerprint, Transfer.response_body).where(
                    Transfer.idempotency_key == idempotency_key
                )
            )
            existing_fingerprint, cached = result.one_or_none() or (None, None)
            if existing_fingerprint is not None and existing_fingerprint != fingerprint:
                raise HTTPException(
                    status_code=409,
                    detail="Idempotency key was already used for a different request",
                )
            if cached is None:
                raise HTTPException(status_code=409, detail="Transfer is still processing")
            return cached, False

        if data.source_wallet_id == data.destination_wallet_id:
            raise HTTPException(status_code=400, detail="Source and destination wallets must differ")

        wallet_ids = sorted((data.source_wallet_id, data.destination_wallet_id), key=str)
        result = await session.execute(select(Wallet).where(Wallet.id.in_(wallet_ids)).with_for_update())
        wallets = {wallet.id: wallet for wallet in result.scalars().all()}
        source = wallets.get(data.source_wallet_id)
        destination = wallets.get(data.destination_wallet_id)
        if source is None or destination is None:
            raise HTTPException(status_code=404, detail="Wallet not found")
        if source.currency != destination.currency:
            raise HTTPException(status_code=400, detail="Wallet currencies must match")
        amount = data.amount.quantize(Decimal("0.0001"))
        if source.balance < amount:
            raise HTTPException(status_code=400, detail="Insufficient funds")

        source.balance -= amount
        destination.balance += amount
        transfer = await session.get(Transfer, transfer_id)
        assert transfer is not None
        transfer.currency = source.currency
        transfer.status = "completed"
        await session.flush()
        body = TransferRead.model_validate(transfer).model_dump(mode="json")
        transfer.response_body = body
        await session.flush()

    return body, True
