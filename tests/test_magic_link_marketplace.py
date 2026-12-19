import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

import pytest

from magic_link_marketplace import BuyerUpdate, SellerAsset, send_buyer_update


class RecordingClient:
    def __init__(self):
        self.calls = []

    def send_email(self, to, subject, body):
        self.calls.append((to, subject, body))
        return {"ok": True, "data": {"message_id": "msg-1"}, "error": None, "metadata": {}}


def test_ready_buyer_receives_order_handoff():
    client = RecordingClient()
    update = BuyerUpdate(
        "buyer@example.com",
        "order-1042",
        SellerAsset("asset-77", "seller-12", "clinical appointment summary"),
        "ready_for_handoff",
    )

    result = send_buyer_update(client, update, "https://market.example/sign-in")

    assert result["data"]["message_id"] == "msg-1"
    assert len(client.calls) == 1
    assert "order-1042" in client.calls[0][2]
    assert "clinical appointment summary" in client.calls[0][2]


def test_unready_buyer_is_rejected_before_delivery():
    client = RecordingClient()
    update = BuyerUpdate("buyer@example.com", "order-1042", SellerAsset("a", "s", "item"), "pending")

    with pytest.raises(ValueError):
        send_buyer_update(client, update, "https://market.example/sign-in")

    assert client.calls == []
