from uuid import uuid4

class ChannelClientFake:
    def send_text(self, external_id: str, text: str) -> str:
        return f"fake-{uuid4()}"
