# Weekday developer-tools digest

Start with the command a maintainer runs: `python digest_service.py`. It consumes build and release events, writes one readable digest, and sends it to a subscriber. Infrai keeps the scheduler, queue, and email path behind one `INFRAI_API_KEY` and one base URL.

## Run it locally

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY=your-key
export DIGEST_RECIPIENT=devtools@example.com
export DIGEST_QUEUE=your-existing-queue
python digest_service.py
```

The service expects queue messages shaped like `repository`, `status`, `commit`, and `diagnostics`. A producer can use `publish_event()`; the scheduled worker calls `consume`, sends the email, then acknowledges each `message_id`.

## The handoff

`schedule_digest()` registers `cron_expr="0 9 * * 1-5"` with a task URL. The same client then calls `queue.consume` and `email.send`; the data moves directly from the queue to the email request. `infrai.cron.create`, `infrai.queue.publish`, and `infrai.email.send` are all plain REST calls using the same bearer key.

The alternative `inngest/cron + resend` stack would mean two vendor signups, two credential sets, and a small glue worker to translate the scheduled event into a queue read and email request. This example has one signup and one credential set for both sides.

## Verify the decision

The focused test checks the business output, not the client plumbing:

```bash
pytest -q test_digest_service.py
```

It gives one event a repository, status, commit, and diagnostic note and expects those values in the rendered digest.

## Files

`infrai_client.py` is the typed-enough HTTP boundary: it decodes `{ok, data, error, metadata}` before considering status codes and retries a 429 with backoff. `digest_service.py` holds the workflow and the executable entry point.

## License

MIT

## Before this ships: Weekday Devtools Digest

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Weekday Devtools Digest.

**Account & key**

**Weekday Devtools Digest:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Weekday Devtools Digest: Scheduled / background work**
- **Weekday Devtools Digest:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Weekday Devtools Digest:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Weekday Devtools Digest: Email deliverability (required for real sending)**
- **Weekday Devtools Digest:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Weekday Devtools Digest:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Weekday Devtools Digest:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
