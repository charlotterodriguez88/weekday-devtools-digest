import os
import time
import uuid
from types import SimpleNamespace
from typing import Any

import requests


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc") -> None:
        self.base_url = base_url.rstrip("/")
        self.key = os.environ["INFRAI_API_KEY"]

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        headers = {"Authorization": f"Bearer {self.key}"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        headers["Idempotency-Key"] = str(uuid.uuid4())
        for attempt in range(3):
            response = requests.request(method, f"{self.base_url}{path}", json=payload, headers=headers, timeout=30)
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if response.status_code == 429 and attempt < 2:
                    retry_after = response.headers.get("Retry-After")
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
                raise InfraiError(str(error.get("code", "REQUEST_FAILED")), error, response.status_code)
            return envelope.get("data") or {}
        raise InfraiError("RATE_LIMITED", {}, 429)

    def _post(self, path: str, payload: dict) -> dict:
        return self._request("POST", path, payload)

    def _get(self, path: str) -> dict:
        return self._request("GET", path)

    def cron_create(self, cron_expr: str, task: str) -> dict:
        return self._post("/v1/cron/create", {"cron_expr": cron_expr, "task": task})

    def queue_publish(self, queue: str, payload: dict) -> dict:
        return self._post("/v1/queue/publish", {"queue": queue, "payload": payload})

    def queue_consume(self, queue: str, max_messages: int, visibility_timeout: int) -> dict:
        return self._post("/v1/queue/consume", {"queue": queue, "max_messages": max_messages, "visibility_timeout": visibility_timeout})

    def queue_ack(self, queue: str, message_id: str) -> dict:
        return self._post("/v1/queue/ack", {"queue": queue, "message_id": message_id})

    def email_send(self, to: str, subject: str, html: str) -> dict:
        return self._post("/v1/email/batch/send", {"messages": [{"to": [to], "subject": subject, "html": html}]})


_client = InfraiClient
_instance = None


def _get_client() -> InfraiClient:
    global _instance
    if _instance is None:
        _instance = _client()
    return _instance


infrai = SimpleNamespace(
    cron=SimpleNamespace(create=lambda **kw: _get_client().cron_create(**kw)),
    queue=SimpleNamespace(
        publish=lambda **kw: _get_client().queue_publish(**kw),
        consume=lambda **kw: _get_client().queue_consume(**kw),
        ack=lambda **kw: _get_client().queue_ack(**kw),
    ),
    email=SimpleNamespace(send=lambda **kw: _get_client().email_send(**kw)),
)
