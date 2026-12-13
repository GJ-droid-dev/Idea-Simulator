# Accounts, sessions and the privacy of saved ideas

Before this change, `GET /api/v1/history` was unauthenticated and returned every
stored session — including each record's full `answers` and `twin` — to anybody
who could reach the deployed URL. Closing that is the point of this work.

## What is now true

- Every `/api/v1/history` route requires a signed-in, email-verified account.
- A record's owner is taken from the session cookie, never from the request body.
- The list endpoint returns summaries only; the full transcript comes from
  `GET /api/v1/history/{session_id}`, and only to its owner.
- A session the caller does not own answers **404**, not 403 — whether somebody
  else's record exists is not the caller's business.
- Records written before accounts existed are **orphaned** and served to nobody.

## Password policy

Enforced in `server/app/auth/passwords.py`; the signup form reads the same rules
from `GET /api/v1/auth/policy`, so the two cannot drift apart.

| Rule | Value |
| --- | --- |
| Minimum length | 12 characters |
| Maximum length | 128 characters |
| Composition rules | **none** — no forced symbols, digits or mixed case |
| Breach list | rejected if it appears in `app/auth/common_passwords.txt`, either exactly or as the base left after trailing digits/punctuation are stripped (`password2026!` → `password`) |
| Trivial patterns | single repeated character, straight alphabet/keyboard runs, repeated blocks (`abcabcabcabc`) |
| Self-referential | may not contain the email local part, `venturesim`, or `ideasimulator` |

Hashing is **bcrypt**, cost 12, with a per-password salt. bcrypt ignores anything
past 72 bytes, so the password is SHA-256'd and base64-encoded first — a fixed
44-byte input that preserves the entropy of a long passphrase. Plaintext is never
stored, never logged and never returned.

The breach list is a local file. There is no network call and no paid API, so
adding one later is a drop-in: extend `validate_password`.

## Email normalisation and account enumeration

Addresses are NFKC-normalised, trimmed and casefolded; that normalised form is the
uniqueness key. Gmail-style dots and `+tags` are **not** stripped — for most
providers those are genuinely different mailboxes, and merging them silently
would surprise people.

Responses are chosen so an outsider cannot discover who has an account:

| Action | Behaviour |
| --- | --- |
| Signup, address free | 202, `"Check your email. If that address can be registered…"` |
| Signup, address taken | the **same** 202 and the same body. The existing owner is emailed a notice; nothing is created or changed |
| Resend verification | always the same 202, whether or not the address exists |
| Login, unknown address | 401, `"That email and password combination is not recognised."` |
| Login, wrong password | the same 401, same body. A bcrypt round is spent either way so the timing matches |
| Login, right password but unverified | 403, saying to confirm the address. The caller has already proved they know the password, so this leaks nothing to anyone who does not |

## Sessions: why cookies and not JWT

Chosen: a random 256-bit opaque token in an `HttpOnly; SameSite=Lax` cookie,
resolved server-side on each request. Reasoning is in the module docstring of
`server/app/auth/session_store.py`, in short:

- **Revocation.** A JWT stays valid until it expires. "Sign out everywhere" and
  "that cookie leaked" need a deny-list, which is the session table again with
  extra steps.
- **Handling.** A JWT is normally read by page scripts, so XSS can reach it. An
  `HttpOnly` cookie cannot be read by anything this SPA runs.
- **No signing secret** to hold, rotate or leak.

Tokens are stored only as SHA-256 digests, so `sessions.json` is not a bag of live
credentials. Lifetimes: 14 days absolute, 7 days idle. `SameSite=Lax` is also the
CSRF defence — the browser will not attach the cookie to a cross-site POST, and
the API and SPA share an origin in production. `Secure` is set whenever
`ENVIRONMENT=production`.

`POST /api/v1/auth/sessions/revoke-all` drops every session for the account.

## Email verification

`POST /api/v1/auth/signup` issues a token (32 random bytes, stored hashed) that is
**single-use** and expires in **24 hours**. Issuing a new one invalidates the
previous one, so a forwarded old link stops working. Verifying also signs the user
in, which is safe: the token was single-use, short-lived, and only ever reached the
address being confirmed.

### Sending the mail

`server/app/auth/email_sender.py` defines a one-method interface. With
`EMAIL_PROVIDER` unset, the logging sender writes the link to the application log —
correct for development, and loudly wrong in production, where every send logs an
error and startup logs a warning.

**Brevo is implemented.** It is the provider here because it verifies a
*single sender address* — any mailbox you control, a free one included — where
Resend and Postmark need a domain you can add DNS records to. VentureSim is
served from a Fly subdomain nobody on this project owns, so a domain-only
provider could not send to real users at all.

Verify the sender at brevo.com (Senders & IP → Senders), then set three
secrets:

```bash
fly secrets set \
  EMAIL_PROVIDER=brevo \
  BREVO_API_KEY='<key from brevo.com SMTP & API>' \
  EMAIL_FROM='VentureSim <the-verified-address>' \
  --app venturesim-api
```

`EMAIL_FROM` accepts `Name <a@b.com>` or a bare `a@b.com`; it is split into the
name and address fields Brevo wants. The address must be one Brevo has
verified, or it answers 400 `sender not valid`.

**A send never raises.** The account is created before the email goes out, so a
provider that is slow, down or misconfigured would otherwise turn a successful
signup into a 500. Failures are logged and the user recovers with "resend
confirmation". For the same reason a missing `BREVO_API_KEY`, or an
`EMAIL_FROM` with no address in it, falls back to the logging sender with a
loud error rather than refusing to boot: a bad email secret must not be able to
take the API down.

To add a different provider: a class with a `send` method and one `elif` in
`get_email_sender()`. Nothing else in the app changes.

### Running without email: `AUTO_VERIFY_SIGNUPS`

While no provider is configured, a new account cannot be confirmed and so
cannot sign in — signup works and then dead-ends. Setting
`AUTO_VERIFY_SIGNUPS=true` makes a new account active the moment it is
created, with the password the person chose.

```bash
fly secrets set AUTO_VERIFY_SIGNUPS=true --app venturesim-api
```

**This turns email confirmation off.** Nothing then proves a person controls
the address they signed up with, so anyone can register under someone else's.
That is the trade for being able to take signups at all. Turn it off the same
day the Brevo secrets go in:

```bash
fly secrets unset AUTO_VERIFY_SIGNUPS --app venturesim-api
```

It is a deliberate flag rather than something inferred from `EMAIL_PROVIDER`
being unset, so a provider that is merely misconfigured cannot silently switch
confirmation off. It defaults to off, only `1/true/yes/on` enable it, and the
app logs an error on every startup while it is on.

Accounts created this way are indistinguishable afterwards from confirmed
ones. If you later want them re-confirmed, that has to be done deliberately —
nothing marks them.

## Changing a password

`POST /api/v1/auth/password` with `current_password` and `new_password`, as the
signed-in user. The current password must be proved, the new one goes through
the same policy as signup, and it must differ from the current one.

Every other session is revoked and the caller gets a fresh one, so changing a
password signs out every other device but not the tab doing it. That is half
the point: rotating a leaked password while someone else's session stays live
would not have fixed anything.

There is no reset-by-email flow. A forgotten password still needs a working
email provider.

## Migrating `chat_history.json`

```bash
cd server
python scripts/migrate_chat_history_owners.py --dry-run   # report
python scripts/migrate_chat_history_owners.py             # migrate
```

A timestamped backup is written next to the file first.

**The rule, and why.** Every record written before accounts existed gets
`user_id: null`, which means orphaned: still on disk, served to nobody. Assigning
them to the first account to sign up would hand one founder everybody else's
business ideas — the exact leak this change closes. Deleting them would destroy
work the real owner may still want. Orphaning keeps the data and gives it to no
one.

`GET /api/v1/admin/history/orphaned` lists them for an admin — titles and dates
only, never `answers` or `twin` — and
`POST /api/v1/admin/history/orphaned/{session_id}/assign?user_id=…` hands one over
once its owner is actually known.

## Admin

Admin is a **flag on an account** (`User.is_admin`), checked against the session
on every admin request. There is no admin passkey and no separate admin login:
an admin signs in at the ordinary sign-in screen and finds an **Admin console**
item in their own account menu.

The shared passkey is gone as a *credential* — the secret it lived in is now
the seeded account's first password, and nothing else (see below). It was the
wrong shape for the job:

- it said *someone with the key* was calling, never *who*;
- it was presented in a header, so any caller could try it;
- the client cached it in `sessionStorage`, which is scoped to the browser tab
  and not to the account, so it outlived both sign-out and sign-in. A founder
  signing in to a tab where an admin had worked got the editor already open.

### Two tiers

Editing the questionnaire and deciding who may edit it are different powers,
so they are held by different accounts.

| | questionnaire | grant/withdraw admin |
| --- | --- | --- |
| founder | no | no |
| **granted admin** (`is_admin`) | yes | **no** |
| **the admin account** (`is_owner`) | yes | yes |

Admin therefore cannot spread sideways: an account given admin cannot pass it
on, so **every admin traces back to the one account the deployment owner
controls**.

Ownership is *derived from configuration* (`is_owner_email`), never stored and
never granted through the API. No request can confer it, because no endpoint
changes an account's address. `is_owner` appears on `UserPublic` so the client
can hide what it must not offer; the server refuses it regardless.

### The answers a caller gets

| Caller | questionnaire | People |
| --- | --- | --- |
| not signed in | `401` | `401` |
| signed in, founder | `403` | `403` |
| granted admin | `200` | `403` |
| the admin account | `200` | `200` |

`require_user` gives the 401, `require_admin` the first 403 and `require_owner`
the second, so "who are you", "may you administer" and "may you appoint" stay
three separate questions.

The admin account's own admin cannot be withdrawn (`409`) — it is the only
account that can grant admin, so demoting it would leave an app full of admins
and no way to appoint or remove one.

### The admin account

Admin starts at one account, `admin@venturesim.app`. It is a **role account,
not a person's mailbox**: admin is not tied to whoever happened to set the app
up, and the address needs to receive no mail.

The deployment **creates it at boot**, verified and with admin, using
`VENTURESIM_ADMIN_KEY` as its initial password. That is the same secret the old
passkey lived in, which is the point: the passkey stops being a floating value
anyone could present and becomes the password of one account that can be named,
audited and revoked.

Creating it is not only convenient. Email confirmation is currently off
(`AUTO_VERIFY_SIGNUPS`), so if the admin address had no account behind it, **the
first stranger to sign up under that address would be an admin.** Seeding it at
boot closes that door before anyone can walk through it.

Three properties worth keeping:

- An **existing** account is never re-seeded. A restart cannot reset an admin's
  password behind their back.
- A signup attempt on the address is refused at the store, in any casing. The
  API still answers `202` so it does not leak which addresses are registered,
  and sends the real owner a "someone tried to sign up" notice.
- `VENTURESIM_ADMIN_EMAILS` overrides the default if you want a different
  address, or several.

**After the first sign-in: change the password, then remove
`VENTURESIM_ADMIN_KEY` from the deployment.** It has done its one job, and the
app logs a warning saying so.

### Granting and withdrawing afterwards

The admin account manages admin from **Admin console → People**. A granted
admin does not see that tab at all, and is refused these routes:

- `GET /api/v1/admin/users` — every account: address, whether the email is
  confirmed, when it was created, and whether it holds admin. No password hashes.
- `POST /api/v1/admin/users/{user_id}/admin` with `{"is_admin": true|false}`.

That area grants and withdraws admin and does nothing else. It cannot create an
account, change an address or reset a password; those routes do not exist, and a
test asserts they stay that way.

Withdrawing the **last** admin is refused with `409`, as is withdrawing the
admin account's own.

## Environment variables

| Name | Required | Default | Purpose |
| --- | --- | --- | --- |
| `VENTURESIM_ADMIN_KEY` | yes at first boot | — | initial password for the seeded admin account. Remove it once the password has been changed |
| `VENTURESIM_ADMIN_EMAILS` | no | `admin@venturesim.app` | comma-separated addresses that hold admin and are seeded at boot |
| `ENVIRONMENT` | no | `development` | `production` turns on `Secure` cookies and warns when no bootstrap secret is set |
| `VENTURESIM_DATA_DIR` | no | `server/app/data` | where the JSON stores live. Set to `/app/data` in `fly.toml` so the volume is used |
| `ALLOWED_ORIGINS` | no | dev: localhost:5173; prod: `PUBLIC_APP_URL` | CORS allow-list. The old `*` is gone — it is invalid with credentialed requests |
| `PUBLIC_APP_URL` | no | the Fly URL in production | the origin verification links point at |
| `EMAIL_PROVIDER` | no | unset (logging sender) | `brevo` to deliver mail; unset logs the link instead |
| `AUTO_VERIFY_SIGNUPS` | no | off | **turns email confirmation off.** New accounts are usable immediately |
| `BREVO_API_KEY` | with `EMAIL_PROVIDER=brevo` | — | Brevo API key. Missing falls back to logging, loudly |
| `EMAIL_FROM` | with `EMAIL_PROVIDER=brevo` | — | sender, e.g. `VentureSim <a@b.com>`. Must be verified at Brevo |

### The Fly volume now actually holds the data

`fly.toml` mounts a volume at `/app/data`, but `WORKDIR` is `/app` and the stores
defaulted to `server/app/data`, i.e. `/app/app/data` — inside the image, discarded
on every deploy. Nothing had been persisting. That was survivable when the only
casualty was saved conversations; with accounts in the picture it would have
wiped the user table on each deploy.

`fly.toml` now sets `VENTURESIM_DATA_DIR = '/app/data'`, so `users.json`,
`sessions.json`, `email_verification.json` and `chat_history.json` live on the
volume.

Two things to expect on the first deploy after this change:

- **`questions.json` moves to the volume.** It will not be there yet, so the
  questionnaire reseeds from `catalog.py` once. Admin edits were already being
  lost on every deploy, so nothing is actually lost — but the defaults reappear.
- **Benchmarks are unaffected.** `benchmark_sql.py` resolves its Parquet files
  from the image, not from `VENTURESIM_DATA_DIR`, so they keep working.

Verified by booting with `ENVIRONMENT=production` against an empty data directory:
health, questionnaire, benchmarks, anonymous 401 and signup all behave, `Secure`
is set on the session cookie, and CORS is limited to the public origin.

## Storage

JSON files, following the pattern already in the repo (`QuestionStore`,
`ChatHistoryStore`): `users.json`, `sessions.json`, `email_verification.json`,
`chat_history.json`. No database was added.

Writes are serialised by a process-wide lock and written via a temp file and
atomic rename, so a crash mid-write cannot truncate the file. Two *processes*
would still race, so **keep this app at one process** — no `uvicorn --workers 2`,
and one Fly machine. Moving to SQLite or Postgres is the right call before that
changes, or before the user table gets large enough that rewriting the whole file
per signup hurts.

## Tests

`server/tests/test_auth.py`. The two that matter most:

- `test_history_rejects_anonymous_caller` — every history route answers 401 to a
  signed-out caller.
- `test_history_never_returns_another_users_record` — Bob cannot list, read,
  delete or overwrite Alice's saved session.

Also covered: owner taken from the session not the payload, orphaned legacy
records served to nobody, single-use verification tokens, logout and
revoke-all, HTTP-only cookie flags, non-enumerating signup/login/resend
responses, the password policy, rate limiting, and the admin role.

`server/tests/conftest.py` points the stores at a throwaway directory, so the
suite never touches real data. It deliberately sets no admin address: a test
that needs an admin grants the flag explicitly.
