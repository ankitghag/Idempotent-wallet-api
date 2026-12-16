from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.db.session import SessionFactory
from app.modules.transfers.models import Transfer
from app.modules.wallets.models import Wallet


async def create_wallet(client, test_marker: str, owner_id: str, balance: str = "0.0000") -> dict:
    response = await client.post(
        "/api/v1/wallets", json={"owner_id": f"{test_marker}-{owner_id}", "currency": "USD"}
    )
    assert response.status_code == 201
    wallet = response.json()
    # Fund through the database fixture; the public API currently creates zero-balance wallets.
    async with SessionFactory() as session:
        row = await session.get(Wallet, wallet["id"])
        row.balance = Decimal(balance)
        await session.commit()
    return wallet


@pytest.mark.asyncio
async def test_transfer_success_updates_balances_and_returns_completed_transfer(api_client, test_marker):
    source = await create_wallet(api_client, test_marker, "sender", "20.0000")
    destination = await create_wallet(api_client, test_marker, "recipient", "5.0000")

    response = await api_client.post(
        "/api/v1/transfers",
        headers={"Idempotency-Key": f"{test_marker}-success-1"},
        json={
            "source_wallet_id": source["id"],
            "destination_wallet_id": destination["id"],
            "amount": "7.0000",
        },
    )

    assert response.status_code == 201
    assert response.json()["status"] == "completed"
    async with SessionFactory() as session:
        sender = await session.get(Wallet, source["id"])
        recipient = await session.get(Wallet, destination["id"])
        assert sender.balance == Decimal("13.0000")
        assert recipient.balance == Decimal("12.0000")


@pytest.mark.asyncio
async def test_replay_with_same_key_returns_original_transfer_without_moving_funds_again(api_client, test_marker):
    source = await create_wallet(api_client, test_marker, "sender", "20.0000")
    destination = await create_wallet(api_client, test_marker, "recipient")
    payload = {
        "source_wallet_id": source["id"],
        "destination_wallet_id": destination["id"],
        "amount": "7.0000",
    }

    first = await api_client.post(
        "/api/v1/transfers", headers={"Idempotency-Key": f"{test_marker}-retry-1"}, json=payload
    )
    replay = await api_client.post(
        "/api/v1/transfers", headers={"Idempotency-Key": f"{test_marker}-retry-1"}, json=payload
    )

    assert first.status_code == replay.status_code == 201
    assert replay.json() == first.json()
    async with SessionFactory() as session:
        sender = await session.get(Wallet, source["id"])
        count = await session.scalar(
            select(func.count()).select_from(Transfer).where(
                Transfer.idempotency_key.like(f"{test_marker}-%")
            )
        )
        assert sender.balance == Decimal("13.0000")
        assert count == 1


@pytest.mark.asyncio
async def test_same_key_with_different_request_returns_conflict(api_client, test_marker):
    source = await create_wallet(api_client, test_marker, "sender", "20.0000")
    destination = await create_wallet(api_client, test_marker, "recipient")
    base_payload = {
        "source_wallet_id": source["id"],
        "destination_wallet_id": destination["id"],
        "amount": "3.0000",
    }
    first = await api_client.post(
        "/api/v1/transfers", headers={"Idempotency-Key": f"{test_marker}-conflict-1"}, json=base_payload
    )
    changed_payload = {**base_payload, "amount": "4.0000"}

    conflict = await api_client.post(
        "/api/v1/transfers", headers={"Idempotency-Key": f"{test_marker}-conflict-1"}, json=changed_payload
    )

    assert first.status_code == 201
    assert conflict.status_code == 409


@pytest.mark.asyncio
async def test_insufficient_funds_returns_error_without_changing_balances(api_client, test_marker):
    source = await create_wallet(api_client, test_marker, "sender", "2.0000")
    destination = await create_wallet(api_client, test_marker, "recipient", "1.0000")

    response = await api_client.post(
        "/api/v1/transfers",
        headers={"Idempotency-Key": f"{test_marker}-insufficient-1"},
        json={
            "source_wallet_id": source["id"],
            "destination_wallet_id": destination["id"],
            "amount": "3.0000",
        },
    )

    assert response.status_code == 400
    async with SessionFactory() as session:
        sender = await session.get(Wallet, source["id"])
        recipient = await session.get(Wallet, destination["id"])
        count = await session.scalar(
            select(func.count()).select_from(Transfer).where(
                Transfer.idempotency_key.like(f"{test_marker}-%")
            )
        )
        assert sender.balance == Decimal("2.0000")
        assert recipient.balance == Decimal("1.0000")
        assert count == 0
