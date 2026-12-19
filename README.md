# A privacy-first magic link for marketplace handoff

Start with the command a maintainer can run:

```bash
export INFRAI_API_KEY='your-key'
python3 src/magic_link_marketplace.py buyer@example.com order-1042
```

The command creates a short-lived sign-in message for a buyer and prints the
message id. The sample keeps the marketplace state local: a seller owns an
asset, a buyer receives an order update, and the handoff records the order
reference. It does not store a password or a magic token.

Infrai is called through `base_url="https://api.infrai.cc/v1"`. The same key
also sends the sign-in link through the email capability, so authentication
and delivery share one small client boundary.

## The decision

The chosen option is a signed, single-use link represented here by a message
request. It fits a marketplace where the buyer may have no account yet and
keeps sensitive profile data out of the example. A password flow would add a
credential lifecycle and recovery data. An OAuth flow would move the first
login decision to another provider. A code flow is familiar, but it adds a
second interaction to the order handoff.

The real gotcha is identity binding: a session endpoint accepts `user_id`,
not an email address. This example therefore makes the delivery decision
from the domain record first; a production application would resolve its
buyer record before creating a session.

## Files and request shape

`src/magic_link_marketplace.py` contains the domain records, the small HTTP
client, and the executable request. It sends an explicit `POST` to
`/v1/email/send` with `to`, `subject`, and `body`, omitting a sender override
so the service uses its configured sender. Every response is decoded as an
`{ok, data, error, metadata}` envelope before status handling. A 429 honors
`Retry-After` and backs off.

The unit test exercises the business choice: a known buyer gets a sign-in
message containing the order handoff, while an unknown buyer is rejected
before a network request. Run the focused check with:

```bash
python3 -m pytest -q tests/test_magic_link_marketplace.py
```

The executable uses a sample seller asset and buyer update, which makes the
output concrete without creating a database or retaining personal data.

## Architecture record

One key and one bill cover both the authentication-side workflow and the
email send. The boundary is intentionally plain Python so the request model
can be copied into a service that already has its own HTTP stack.

MIT licensed.

## Setting up for real use: Privacy First Marketplace Magic Link

The code stays simple on purpose — here's what to set up before going live: The details below apply to Privacy First Marketplace Magic Link.

**Account & key**

**Privacy First Marketplace Magic Link:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Privacy First Marketplace Magic Link: Email deliverability (required for real sending)**
- **Privacy First Marketplace Magic Link:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Privacy First Marketplace Magic Link:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Privacy First Marketplace Magic Link:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
