import asyncio
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.db.session import SessionFactory
from app.modules.transfers.models import Transfer
from app.modules.wallets.models import Wallet
from tests.test_transfer_api import create_wallet


@pytest.mark.asyncio
async def test_concurrent_identical_requests_create_one_transfer(api_client, test_marker):
    source = await create_wallet(api_client, test_marker, "concurrent-sender", "20.0000")
    destination = await create_wallet(api_client, test_marker, "concurrent-recipient")
    payload = {
        "source_wallet_id": source["id"],
        "destination_wallet_id": destination["id"],
        "amount": "7.0000",
    }

    responses = await asyncio.gather(
        *[
            api_client.post(
                "/api/v1/transfers", headers={"Idempotency-Key": f"{test_marker}-race-same-key"}, json=payload
            )
            for _ in range(8)
        ]
    )

    assert all(response.status_code == 201 for response in responses)
    assert all(response.json() == responses[0].json() for response in responses)
    async with SessionFactory() as session:
        sender = await session.get(Wallet, source["id"])
        recipient = await session.get(Wallet, destination["id"])
        transfer_count = await session.scalar(
            select(func.count()).select_from(Transfer).where(
                Transfer.idempotency_key.like(f"{test_marker}-%")
            )
        )
        assert sender.balance == Decimal("13.0000")
        assert recipient.balance == Decimal("7.0000")
        assert transfer_count == 1


@pytest.mark.asyncio
async def test_concurrent_transfers_cannot_spend_same_funds_twice(api_client, test_marker):
    source = await create_wallet(api_client, test_marker, "limited-sender", "10.0000")
    destination_one = await create_wallet(api_client, test_marker, "recipient-one")
    destination_two = await create_wallet(api_client, test_marker, "recipient-two")
    payloads = [
        {
            "source_wallet_id": source["id"],
            "destination_wallet_id": destination_one["id"],
            "amount": "7.0000",
        },
        {
            "source_wallet_id": source["id"],
            "destination_wallet_id": destination_two["id"],
            "amount": "7.0000",
        },
    ]

    responses = await asyncio.gather(
        *[
            api_client.post(
                "/api/v1/transfers", headers={"Idempotency-Key": f"{test_marker}-race-spend-{index}"}, json=payload
            )
            for index, payload in enumerate(payloads)
        ]
    )

    assert sorted(response.status_code for response in responses) == [201, 400]
    async with SessionFactory() as session:
        sender = await session.get(Wallet, source["id"])
        recipient_balances = [
            await session.get(Wallet, destination_one["id"]),
            await session.get(Wallet, destination_two["id"]),
        ]
        transfer_count = await session.scalar(
            select(func.count()).select_from(Transfer).where(
                Transfer.idempotency_key.like(f"{test_marker}-%")
            )
        )
        assert sender.balance == Decimal("3.0000")
        assert sum((wallet.balance for wallet in recipient_balances), Decimal("0")) == Decimal("7.0000")
        assert transfer_count == 1
