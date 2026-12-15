from digest_service import BuildEvent, render_digest


def test_digest_lists_release_and_diagnostics_for_each_event():
    events = [BuildEvent("payments-api", "passed", "a1b2c3", "18 tests")]
    assert render_digest(events) == "Developer tools digest\n\npayments-api: passed (a1b2c3) - 18 tests"


def test_client_sends_required_queue_and_batch_fields(monkeypatch):
    from infrai_client import InfraiClient

    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    client = InfraiClient()
    calls = []
    monkeypatch.setattr(client, "_post", lambda path, payload: calls.append((path, payload)))
    client.queue_publish(queue="builds", payload={"status": "passed"})
    client.queue_consume(queue="builds", max_messages=50, visibility_timeout=60)
    client.queue_ack(queue="builds", message_id="message-1")
    client.email_send(to="subscriber@example.com", subject="Digest", html="Passed")
    assert calls == [
        ("/v1/queue/publish", {"queue": "builds", "payload": {"status": "passed"}}),
        ("/v1/queue/consume", {"queue": "builds", "max_messages": 50, "visibility_timeout": 60}),
        ("/v1/queue/ack", {"queue": "builds", "message_id": "message-1"}),
        ("/v1/email/batch/send", {"messages": [{"to": ["subscriber@example.com"], "subject": "Digest", "html": "Passed"}]}),
    ]
