# Work IQ content seeding and reset (ticket #12)

`python3 -m miq_demo.workiq_seed` puts the Microsoft 365 evidence that Work IQ retrieves for Karel into the demo
tenant. Everything is generated from `src/miq_demo/scenario.toml` (`[workiq.*]`) and the `DEMO_DATE` by
`miq_demo.m365_content.generate_m365`, and is checked by `python3 -m miq_demo.validate` (`m365-*` facts) before any
write. Run it from the checkout holding the azd env, `.env.users` and `.env.apps`, or pass `--root <that checkout>`.
It refuses to run unless `az` is signed in to the fixed demo tenant/subscription and the seeder app token belongs to
the demo tenant. It needs no admin Graph token: writes use the seeder app or a sender's own delegated token.

## What is seeded

| Item | Where | How | Timestamp |
| --- | --- | --- | --- |
| Northwind notice (`martin.kucera@northwind.example`) | Jana's Inbox | seeder app, Graph create in `inbox` with MAPI `PR_MESSAGE_FLAGS=1` (received, not draft) | D‑1 22:14 Prague, `PR_MESSAGE_DELIVERY_TIME`/`PR_CLIENT_SUBMIT_TIME` |
| Klaus (`klaus.weber@fabrikam.example`): "December is critical", #4711 | Jana's Inbox | same | D‑1 16:35 Prague |
| Lukáš → Jana: Tailwind max 6 000 ks in December | Teams 1:1 | **Lukáš's own delegated token** | time of seeding (Teams cannot backdate) |
| Martina → Jana: on leave, Pavel approves | Teams 1:1 | **Martina's own delegated token** | time of seeding |
| Martina's out-of-office naming Pavel (UPN) | Martina's mailbox settings | seeder app, internal audience only | n/a |
| "Porada vedení" 14:00–15:00, Zasedačka Zlín | Jana's calendar, attendees Pavel + Lukáš | seeder app | DEMO_DATE 14:00 Europe/Prague |

Teams cannot backdate, so a chat must not depend on when it was posted: Lukáš's text is date-free, and Martina's
names the absolute end of her leave (`do {leave_until}`, the same date as her out-of-office reply). Her earlier
relative wording ("tento a příští týden") had already ended by the demo date when it was posted on 11 Nov. Jana's
Work IQ cannot read another user's auto-reply, so the chat is the only leave evidence she can retrieve. `verify` reports each item's
count, sender, `receivedDateTime` and expected value, the meeting start in UTC, and, for chats, the sender's user id.

## Markers and reset scope

Emails and the meeting carry the single-value extended property
`String {…} Name MiqDemoSeed` = `miq-demo-seed:email:<key>` / `miq-demo-seed:event:porada`; reset finds them only by that
filter. `reset` touches nothing else except:

* Jana's drafts (`isDraft`) whose recipients are non-empty and **all** demo addresses (personas plus the fictional
  Northwind/Klaus senders): these are drafts that Karel created during a demo run;
* Jana's draft events whose attendees are only demo personas;
* Martina's automatic replies, disabled only if the internal message is ours (names Pavel's UPN);
* in each seeded chat, only messages sent by Lukáš/Martina whose text exactly matches the seeded text or a text the
  scenario lists as `superseded` (soft delete with the sender's delegated token; Graph has no app permission for
  this). `seed` also soft-deletes such superseded seeded texts before posting the current one; other messages,
  including the sender's own, are kept.

To reseed for a new date: `reset`, then `seed --date YYYY-MM-DD`. Re-running `seed` on the same date is a no-op. `seed --only chat:<key>`
(e.g. `chat:martina`) corrects one Teams message alone: it soft-deletes that sender's exact superseded seeded texts
and posts the current text. No mail, automatic reply or calendar write happens, so no meeting invitation or
cancellation is sent; `verify` then reads back every item. `--only` with any command other than `seed`, or with a
key that is not a seeded chat, is refused before any configuration, sign-in or Graph call.

### Write guard

All writes go through `scoped()`. It allows only whitelisted routes. The `/users/{x}` segment must be a demo
persona, and delegated tokens must belong to Lukáš or Martina. Every address in a request body must be a persona or
a fictional demo sender, and chat members must be personas. `send`, `reply`, `forward` and `accept` actions are
refused. The meeting invitation reaches only Pavel and Lukáš, and deleting it sends cancellations only to them.
Karel's own draft-only behaviour is not changed.

## Auth gate for Teams (manual)

Posting as Lukáš or Martina needs their delegated token. The stage tries, in order:

1. the cached refresh token in gitignored `.env.seed-tokens`;
2. ROPC with the password from `.env.users`;
3. device code.

In this tenant, ROPC is blocked by the MCAP-managed Conditional Access MFA policy (`AADSTS50079`). `seed` reports
`auth-required` for both chats; it continues with the other items and exits 3. One-time human step:

```sh
python3 -m miq_demo.workiq_seed auth lukas martina --root <config checkout>
```

Open the printed URL, enter the code, and sign in **as the named persona**. Complete MFA registration if asked. A
token for any other account is rejected: the token's `upn` must be the persona. The sender's directory id is resolved
with the app token, because the delegated scopes are Chat-only and `/me` is denied. `verify` then requires each
message's `from.user.id` to equal that id. After that, `seed`/`reset` run unattended from the cached refresh token.

`--non-interactive` also applies to `auth`: it checks cached/ROPC sender authentication without starting a device-code
flow, and fails with the required human action when sign-in is blocked. Demo-day preparation uses this before reset;
the normal `auth lukas martina` command above remains interactive.
