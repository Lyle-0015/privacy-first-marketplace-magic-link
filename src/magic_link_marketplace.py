import json
import os
import sys
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(Exception):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    # Canonical client setting: base_url="https://api.infrai.cc/v1"
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc/v1") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def send_email(self, to: str, subject: str, body: str) -> Dict[str, Any]:
        payload = {"to": to, "subject": subject, "body": body}
        return self._request("POST", "/email/send", payload)

    def _request(self, method: str, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        encoded = json.dumps(payload).encode("utf-8")
        for attempt in range(3):
            request = Request(
                self.base_url + path,
                data=encoded,
                method=method,
                headers={
                    "Authorization": "Bearer " + self.api_key,
                    "Content-Type": "application/json",
                },
            )
            try:
                with urlopen(request, timeout=15) as response:
                    status = response.status
                    headers = response.headers
                    raw = response.read()
            except HTTPError as error:
                status = error.code
                headers = error.headers
                raw = error.read()
            except URLError as error:
                raise InfraiError("TRANSPORT_ERROR", str(error.reason), 0) from error

            try:
                envelope = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise InfraiError("INVALID_RESPONSE", "response was not JSON", status) from error

            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                code = error.get("code", "REQUEST_REJECTED")
                if status == 429 and attempt < 2:
                    retry_after = headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(code, error, status)
            return envelope
        raise InfraiError("REQUEST_REJECTED", "retry limit reached", 429)


@dataclass(frozen=True)
class SellerAsset:
    asset_id: str
    seller_id: str
    title: str


@dataclass(frozen=True)
class BuyerUpdate:
    email: str
    order_id: str
    asset: SellerAsset
    status: str


def magic_link_message(update: BuyerUpdate, link: str) -> str:
    return (
        f"Your order {update.order_id} is ready for handoff.\n"
        f"Asset: {update.asset.title}.\n"
        f"Sign in once: {link}"
    )


def send_buyer_update(client: InfraiClient, update: BuyerUpdate, link: str) -> Dict[str, Any]:
    if not update.email or not update.order_id or update.status != "ready_for_handoff":
        raise ValueError("buyer update is not ready for a sign-in handoff")
    return client.send_email(
        update.email,
        "Sign in to continue your marketplace order",
        magic_link_message(update, link),
    )


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: python3 src/magic_link_marketplace.py BUYER_EMAIL ORDER_ID")
        return 2
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        print("INFRAI_API_KEY is required", file=sys.stderr)
        return 2
    asset = SellerAsset("asset-77", "seller-12", "clinical appointment summary")
    update = BuyerUpdate(sys.argv[1], sys.argv[2], asset, "ready_for_handoff")
    result = send_buyer_update(InfraiClient(api_key), update, "https://market.example/sign-in")
    print(json.dumps({"message_id": result["data"]["message_id"], "order_id": update.order_id}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
