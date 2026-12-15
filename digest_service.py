from dataclasses import dataclass
import os

from infrai_client import infrai


@dataclass(frozen=True)
class BuildEvent:
    repository: str
    status: str
    commit: str
    diagnostics: str


def render_digest(events: list[BuildEvent]) -> str:
    lines = ["Developer tools digest", ""]
    for event in events:
        lines.append(f"{event.repository}: {event.status} ({event.commit}) - {event.diagnostics}")
    return "\n".join(lines)


def publish_event(event: BuildEvent) -> dict:
    return infrai.queue.publish(queue=os.environ["DIGEST_QUEUE"], payload={
        "repository": event.repository,
        "status": event.status,
        "commit": event.commit,
        "diagnostics": event.diagnostics,
    })


def send_scheduled_digest(recipient: str) -> dict:
    result = infrai.queue.consume(queue=os.environ["DIGEST_QUEUE"], max_messages=50, visibility_timeout=60)
    messages = result.get("messages") or []
    events = [BuildEvent(**(message.get("payload") or {})) for message in messages]
    if not events:
        return {"sent": False, "reason": "empty"}
    body = render_digest(events).replace("\n", "<br>")
    delivery = infrai.email.send(to=recipient, subject="Developer tools digest", html=body)
    for message in messages:
        infrai.queue.ack(queue=os.environ["DIGEST_QUEUE"], message_id=message["message_id"])
    return {"sent": True, "message_id": delivery.get("message_id"), "count": len(events)}


def schedule_digest(task_url: str) -> str:
    job = infrai.cron.create(cron_expr="0 9 * * 1-5", task=task_url)
    return str(job["job_id"])


if __name__ == "__main__":
    recipient = os.environ["DIGEST_RECIPIENT"]
    print(send_scheduled_digest(recipient))
