"""Bounded Locust workload for the wallet API."""

import os
import uuid

from locust import HttpUser, between, task


class WalletApiUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def create_wallet(self) -> None:
        # Unique owner IDs keep each request independent and avoid assuming
        # that repeated wallet creation for one owner is idempotent.
        self.client.post(
            "/api/v1/wallets",
            json={"owner_id": f"locust-{uuid.uuid4()}", "currency": "USD"},
            name="POST /api/v1/wallets",
        )


class WalletReadApiUser(HttpUser):
    """Optional read workload, enabled by setting WALLET_ID to an existing UUID."""

    wait_time = between(1, 3)

    def on_start(self) -> None:
        self.wallet_id = os.getenv("WALLET_ID")

    @task
    def get_wallet(self) -> None:
        if not self.wallet_id:
            return
        self.client.get(
            f"/api/v1/wallets/{self.wallet_id}",
            name="GET /api/v1/wallets/{wallet_id}",
        )
