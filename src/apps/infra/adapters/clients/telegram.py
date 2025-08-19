import httpx
from core.ports.clients.messaging import ChannelClient

class TelegramClient:
    def __init__(self, bot_token: str, *, timeout: float = 10.0):
        if not bot_token:
            raise ValueError("bot_token empty.")
        self.base = f"https://api.telegram.org/bot{bot_token}"
        self.timeout = timeout

    def send_text(self, external_id: str, text: str) -> str:
        """
        external_id = Telegram chat_id 
        return the Telegram message_id as a string.
        """
        with httpx.Client(timeout=self.timeout) as cli:
            r = cli.post(
                f"{self.base}/sendMessage",
                json={"chat_id": external_id, "text": text},
            )
            r.raise_for_status()
            data = r.json()
            if not data.get("ok", True):
                # Keep the error message simple to avoid exposing Telegram API details.
                raise RuntimeError("Telegram return error, ok=False.")
            result = data.get("result") or {}
            mid = result.get("message_id")
            if mid is None:
                raise RuntimeError("Telegram answered but no message_id found.")
            return str(mid)
