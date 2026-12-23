<!-- spec-origin: ai -->
> **AI-written spec.** Authored by an AI agent, not by the human.

# Skynet — quota line

> Derived 2026-10-26 from `tools/skynet/DRAFT.md`; the intent is the human's,
> the encoding is an AI interpretation. The ten decisions are recorded at the
> end and in the DRAFT.

## Goal

Skynet's first line is `=== Skynet ===`. It carries no information about the
quota the panel's own usage is spending. The change puts the OpenCode Go quota
and the OpenRouter free-request quota on that line, with the absolute spend,
the percentage used, and two day figures. The tables below it, and their
height/width contract, do not change.

The two figures are different kinds:

- `pace` is the **average rate** since the paid period started, as a
	percentage of the **sustainable daily rate**, `limit / period_days`. At
	100% the current rate exhausts the quota exactly at the reset; at 200% it
	exhausts it halfway through.
- `today` is **today's spend as a percentage of the adaptive daily allowance**:
	the remaining quota spread over the days left in the period from today, so
	that spending exactly 100% each remaining day exhausts the quota at the
	reset. It is therefore 100% or more whenever the quota is exhausted during
	the day. For Go it starts at 0% at the first reading of a UTC day and only
	rises as usage grows; Cursor's is counted from its message log. It is the
	day's runway used — not a rate. It does not move with the time of day.

The rate/share split is the human's 2026-10-26 ruling: pacing is done by
stopping for the day or switching to OpenRouter, so the useful number is how
much of the day's allowance is gone.

Cursor is a third source (`Y23C99K`): its spend is the local message log
rather than a provider meter, and it carries the same used/pace/today
figures, split into the Cursor pool and everything else.

## Architecture

The quota code stays in `tools/skynet.py` (DRAFT Q9 A). It is one feature in
one file: credential lookup, two HTTP readers, the pace functions, the state
file, and the header renderer. The HTTP layer is one function so tests can
replace it; the credential and state functions accept a path so tests can use
temporary files.

```
sample_quota(now, state_path, fetch)
  ├─ read_credentials()
  │    ├─ opencode: access, expires, metadata.server
  │    └─ openrouter: key
  ├─ go_quota(credentials, now, fetch)
  ├─ openrouter_quota(credentials, fetch)
  └─ update_day_state(state_path, go, now)
       ↓
quota_line(quota, width) → one line per source, each ≤ width
```

The local database remains read-only. The quota code never writes to
`opencode.db`; its only write is `~/.local/share/skynet/quota.json`
(DRAFT Q1 A, Q3 A).

## Data sources

### Go

`GET {metadata.server}/api/go/status`, with `Authorization: Bearer <access>`.
`metadata.server` is `https://opencode.ai/console` on the measured account.
Response fields used:

| Field | Meaning |
|---|---|
| `product` | `go` or `go-plus`; display `Go` or `Go+` |
| `access.startsAt` | paid period start, snapped to 00:00Z of its UTC date for the pace; raw kept as `period_start` |
| `access.endsAt` | paid period end, snapped to 00:00Z of its UTC date for the pace |
| `access.meters.month.limitMicroCents` | the period allowance |
| `access.meters.month.usedMicroCents` | the amount used |

`fiveHour` and `week` are present and are **not** shown (DRAFT Q10 A).
Microcents are `1 dollar = 100_000_000`; keep the integers and format only at
render time (DRAFT Q7 A). Both period bounds are snapped to 00:00Z of their
UTC date for the percentage math — the reset clocktime is assumed to be 02:00
local in winter rather than the provider's 16:47:40Z (the human's 2026-12-23
ruling). The raw `access.startsAt` is kept in `period_start` to detect a
provider reset, and the meter itself still resets when the provider resets
`used`.

The meter is not the local `session_message.data.cost` column. For
`opencode-go/deepseek-v4.1-flash` the meter runs at `0.75×` the local list
cost, and the ratio is model-specific. The local `cost` column is **not** a
quota source (DRAFT Q7 A).

### OpenRouter

`GET https://openrouter.ai/api/v1/key`, with `Authorization: Bearer <key>`.
Response field used: `free_model_daily_requests`, with `used` and `limit`,
nested under `data` in the measured response (the top level is accepted too).
This is the free-model daily counter, not all requests; `usage_daily` is paid
dollars and is not shown in the quota line (DRAFT Q5 A, Q6 A).

The counter appears to reset at UTC midnight. Use it as the provider reports it;
do not re-derive a day from local request counts (DRAFT Q6 A).

### Cursor

The local message log, read-only: `session_message` rows of type `assistant`
whose `model.providerID` is `cursor`, with `time_created` in the current
period. There is no provider meter: the two limits and the period end are
configuration in `quota.json`. The period rolls by calendar month
(`period_months`, so a cycle anchored on the 16th stays on the 16th through
28-, 30- and 31-day months) or by a fixed `period_days`; the default ends on
the 16th. Q7's provider-counter rule is reversed for Cursor only.

Cursor bills in two pools with separate allowances, and the log's `cost` is
the model's list price. The **Cursor-models** pool (`grok`, `composer`, `vega`
or the model id `default`) is the cost as it stands: the local catalog already
uses Cursor's own rates and the Token Rate does not apply to it. The
**third-party** pool adds Cursor's Token Rate on Teams and Enterprise —
`$0.25` per million tokens on input, output (reasoning included), cache-read
and cache-write tokens — so `cost` alone is not its meter.

The limits are `cursor_limit` (default `$210`) and `other_limit` (default
`$40`); measured on the enterprise account 2026-11-04, where they sum to
`$250`. A legacy single `limit` is superseded and ignored.

The day share is exact rather than sampled: the message timestamps give the
current UTC day's spend, so a late first read, a restart or an old state file
cannot lose the day. The persisted baseline is derived from it
(`used - day_used`, clamped at zero).

### Credentials

Both credentials live in the SQLite database skynet already opens read-only,
table `credential`:

```
credential(id, integration_id, label, value, connector_id, method_id,
           active, time_created, time_updated)
```

- Go: `integration_id = 'opencode' AND active = 1`. Parse `value` as JSON and
	use `access`, `expires` (milliseconds) and `metadata.server`.
- OpenRouter: `integration_id = 'openrouter'`. Parse `value.key`. If more than
	one row matches, prefer `active = 1`, then the greatest `time_updated`.
- Never log, print or include the access token, refresh token or API key in an
	error message.

### HTTP

`urllib.request` with an explicit `User-Agent: skynet/1.0`, a 3-second timeout,
and `Accept: application/json`. **The default Python User-Agent is rejected by
Cloudflare with `403 error code: 1010`**; the explicit UA is mandatory, not
politeness (DRAFT *One operational gotcha*).

No third-party packages. Catch `HTTPError`, `URLError`, `TimeoutError`,
`OSError`, `json.JSONDecodeError`, `KeyError`, `TypeError` and `ValueError`;
return an unavailable source rather than raising into the renderer.

## Source states

Every source is in one of three states:

| State | Meaning | First-line rendering |
|---|---|---|
| `ok` | data read | the source's fields |
| `unavailable` | configured, but the read failed | `Go ?` / `G ?` / `OR ?` |
| `absent` | not configured, or no such product | no field |

- Missing credential row → `absent`.
- Go token `expires` in the past → `unavailable`; do not call the endpoint
	(DRAFT Q1 A).
- Go endpoint `404` → `absent` (no Go product for this account).
- Go endpoint `200` with `access` null → `absent`.
- Go endpoint `200` with `access` present but a required meter missing →
	`unavailable`.
- OpenRouter key endpoint `200` without `free_model_daily_requests` →
	`unavailable`.
- Any other HTTP/network/JSON failure → `unavailable`.
- A source that is `absent` contributes no field; `unavailable` contributes
	`?` (DRAFT Q8 A).

## Pace math

All times are timezone-aware; `Z` is parsed as `+00:00`. `now` is the current
time.

```
period_days    = (end - start) / 86400
sustainable    = limit / period_days
used_percent   = used / limit * 100
overall_pace   = (used / (now - start in days)) / sustainable * 100
remaining      = limit - day_start_used
days_remaining = (end - utc_midnight(now)) / 86400   (at least 1)
daily_budget   = remaining / days_remaining
today_share    = (used - day_start_used) / daily_budget * 100
```

- `overall_pace` is `None` when `now <= start`, `period_days <= 0` or
	`limit <= 0`.
- `today_share` is `None` when `day_start_used` is `None`,
	`used < day_start_used`, `remaining <= 0` or `days_remaining <= 0`.
- `used_percent` is `None` when `limit <= 0`.
- Render round to the nearest integer. The full `pace` says `72%/d` and the
	full `today` says `42%`; the abbreviated form says `p 72` and `t 42`.
- `100%` is exactly the sustainable rate for `pace`; `200%` exhausts the quota
	in half the period. Tests pin both.

The period start is `access.startsAt`. If the account renews and the API keeps
the original subscription start instead of advancing it, the overall pace
divides by the wrong elapsed time. The implementation cannot detect that from
one response; the DRAFT records it as a known limit.

## Day baseline

The Go API has no daily history. The day share needs a baseline reading. The
human's 2026-10-26 ruling is deliberately pragmatic: **the first successful
read of a new UTC day becomes the baseline**, and usage between 00:00Z and that
read counts as the previous day. The panel therefore does not need to observe
midnight; a login or a late retry starts `today` at 0% from its first reading,
which is close enough. `today ?` is only for Go unavailable.

UTC is the day boundary because OpenRouter's free counter and the Go `week`
meter reset at 00:00Z; the Go `month` meter resets at `access.endsAt`
(16:47:40Z on 2026-11-24), so both period bounds are snapped to 00:00Z of
their UTC date (02:00 local in winter) for the pace rather than treated as
the day reset.

**File:** `~/.local/share/skynet/quota.json` (JSON, version 1):

```json
{
  "version": 1,
  "go": {
    "day": "2026-10-26",
    "day_start_used": 185668768,
    "last_used": 186774741,
    "last_seen": 1792976224,
    "period_start": "2026-10-24T16:47:40Z"
  }
}
```

**Update rules**, on every successful Go read:

1. `today` is the UTC date of `now`, formatted `YYYY-MM-DD`.
2. If the stored `day` differs from `today`, set `day_start_used` to `None`.
	Set `day` to `today`.
3. If `period_start` differs from the stored one and the stored `day` is
	`today`, carry the day's pre-reset spend across: set `day_start_used` to
	the old baseline minus `last_used`. On a new day, set it to `None`
	instead.
4. If `used < last_used` without a period change, set `day_start_used` to
	`None` (the meter reset downward).
5. If `day_start_used` is `None` — a new day, a cold start, a new period on a
	new day or a meter reset — set it to the current `used`. Usage before this
	read counts as the previous day.
6. If `day_start_used` is already set for `today`, keep it.
7. Update `last_used`, `last_seen` and `period_start`.
8. Write atomically: a temporary file in the same directory, then
	`os.replace`. A write failure is not fatal: the current render keeps the
	computed baseline, and the next run starts from its own first reading.

The state file is per-machine and must not be tracked. A missing or corrupt
file is treated as empty state.

## Display

The quota section is **one line per configured source**. The first source whose
fields fit shares the `=== Skynet ===` title line, right-aligned; every further
source gets a line of its own, right-aligned the same way. The line under the
title may also carry the watch's age counter at its left (TERMINAL.md); the
source on that line is fitted to the room the counter leaves and keeps the right
edge. Every line is at most
`width` columns and contains no newline. The space after the title absorbs the
spare columns, so the block reads as separate from the title and its right edge
is the pane's right edge; at the minimum width the gap is one space, and a wider
pane widens the gap, not the block. Sources keep their order: Go, the Cursor
pool, Cursor/other, OpenRouter. The tables below are unchanged.

### Full form

Each source's block is its own fields joined by ` · `, in this order:

| Field | `ok` | `unavailable` |
|---|---|---|
| Go | `Go $1.87/$60 3%` or `Go+ …` | `Go ?` |
| Cursor | `Cursor $2.27/$210 1%` | `Cursor ?` |
| Cursor/other | `Cursor/other $0.84/$40 2%` | `Cursor ?` |
| Pace | `pace 72%/d` after the used/limit field; omitted when the pace is `None` | omitted |
| Today | `today 94%` after the pace; `today ?` when the baseline is missing; omitted when today is `None` | omitted |
| OpenRouter | `OR 29/1000` | `OR ?` |

`absent` sources contribute no line. If every source is `absent`, the section
is `=== Skynet ===`, the current behavior. Each source that has them carries
its own `pace` and `today`: the Go subscription and the two Cursor pools are
separate meters with separate daily allowances.

Dollar formatting:

- `used` dollars: two decimals (`$1.87`).
- `limit` dollars: no decimals when integral (`$60`), otherwise two.
- Percentage: nearest integer (`3%`).
- Pace: nearest integer with `%/d`; today: nearest integer with `%`.

### Abbreviated form (DRAFT Q4 B)

When a source's full block does not fit its line, use the abbreviated labels
and keep every field:

| Field | `ok` | `unavailable` |
|---|---|---|
| Go | `G $1.87/60 3%` or `G+ …` | `G ?` |
| Cursor | `C $2.27/210 1%` | `C ?` |
| Cursor/other | `C/o $0.84/40 2%` | `C ?` |
| Pace | `p 72` | omitted when the source is `?` |
| Today | `t 94` | `t ?` |
| OpenRouter | `OR 29/1000` | `OR ?` |

The abbreviated form is the same field order and join. `p` and `t` keep the
meaning of the full form; the `%/d` decoration on `pace` is dropped for width.

### Drop order

Only when a source's abbreviated block still does not fit are **that source's**
fields dropped, from the right:

1. `today`
2. `pace`
3. shorten the used/limit field: `G $1.87/60 3%` → `G $1.87 3%` → `G 3%`
4. the source's line

A sibling is unaffected: a line is fitted on its own, so one source dropping
fields never removes another. The title is the last thing to survive; when no
source has a field that fits beside it, the section is the title alone.

The acceptance table, with the measured example:

| Width | Lines |
|------:|-------|
| 65+ | `=== Skynet === Go $1.87/$60 3% (5d left) · pace 72%/d · today 94%` then `OR 29/1000` |
| 52–64 | `=== Skynet === G $1.87/60 3% (5d left) · p 72 · t 94` then `OR 29/1000` |
| 45–51 | `=== Skynet === G $1.87/60 3% (5d left) · p 72` then `OR 29/1000` |
| 38–44 | `=== Skynet === G $1.87/60 3% (5d left)` then `OR 29/1000` |
| 28–37 | `=== Skynet === G $1.87/60 3%` then `OR 29/1000` |
| 25–27 | `=== Skynet === G $1.87 3%` then `OR 29/1000` |
| 19–24 | `=== Skynet === G 3%` then `OR 29/1000` |
| 14–18 | `=== Skynet ===` |

The title line in the table sits at its minimum width with a one-space gap
after the title, and the sibling line is right-aligned on its own. A wider pane
keeps each line's block against the right edge, so every line's length equals
`width`. Widths below 14 are out of scope; the title itself is 14 columns. The
function must never return a line longer than `width`. The table is the Go +
OpenRouter example; Cursor adds one line per pool, fitted the same way and
independently.

## Watch and one-shot

- **One-shot:** read each configured source once before the first render; use
	the same 3-second timeout. Update the day state on a successful Go read.
- **Watch:** read at start, then at most once every 60 seconds. The loop
	already blocks for up to one second on inotify; after that it must check
	the quota timer and redraw if it expired, even when the database did not
	change. The pace depends on time, so a redraw must not wait for a database
	write. An inotify wakeup is only a hint: a redraw happens only when
	`db_stamp()` changed since the last frame, because SQLite opens and closes
	the WAL and shared-memory files for a read-only query and those opens must
	not count as database activity.
- A failed read never prevents the tables from rendering; the source's field
	becomes `?` or disappears.
- The fetch is synchronous with a 3-second timeout. A background thread is
	out of scope for this change; if the freeze is noticeable, it is a
	follow-up.

## Requirements

### Credentials

- **R1.1** Read credentials from the existing read-only `DB_PATH`, table
	`credential`.
- **R1.2** The Go credential is the row with `integration_id = 'opencode'` and
	`active = 1`; use `value.access`, `value.expires` and
	`value.metadata.server`.
- **R1.3** The OpenRouter credential is the row with
	`integration_id = 'openrouter'`; use `value.key`. Prefer `active = 1`, then
	the greatest `time_updated`.
- **R1.4** A missing row makes the source `absent`; malformed JSON makes it
	`unavailable`.
- **R1.5** A Go `expires` in the past makes the Go source `unavailable` without
	a network call (DRAFT Q1 A).
- **R1.6** Never write to `opencode.db` and never log a token or key.

### Go

- **R2.1** Request `{server}/api/go/status` with the Bearer access token.
- **R2.2** Every HTTP request sets `User-Agent: skynet/1.0`.
- **R2.3** Parse `product`, `access.startsAt`, `access.endsAt`,
	`meters.month.limitMicroCents` and `meters.month.usedMicroCents`; coerce
	the microcents to `int`.
- **R2.4** Use microcents as integers; `1 dollar = 100_000_000`.
- **R2.5** Display `Go` for `product = "go"` and `Go+` for
	`product = "go-plus"`; take limits from the response, never hardcode.
- **R2.6** A `404` makes Go `absent`; a `200` with `access` null makes it
	`absent`; a required field missing from an otherwise valid response makes it
	`unavailable`.
- **R2.7** 401, 403, network, timeout and JSON errors make Go `unavailable`.
- **R2.8** Do not parse or display `fiveHour` or `week` in the quota line
	(DRAFT Q10 A).
- **R2.9** Snap `access.startsAt` and `access.endsAt` to 00:00Z of their
	respective UTC dates for the period length and pace (the assumed reset
	clocktime is 02:00 local in winter); keep the raw `startsAt` as
	`period_start` and leave the meter's own reset unchanged.

### OpenRouter

- **R3.1** Request `https://openrouter.ai/api/v1/key` with the Bearer key.
- **R3.2** Parse `free_model_daily_requests.used` and `.limit`; coerce both
	to `int`.
- **R3.3** A missing key makes OpenRouter `absent`; a missing
	`free_model_daily_requests` makes it `unavailable`; HTTP/network/JSON errors
	make it `unavailable`.
- **R3.4** Do not re-derive a day from the local database (DRAFT Q6 A).
- **R3.5** Do not display `usage_daily` in the quota line (DRAFT Q5 A).

### Pace

- **R4.1** `period_days = (end - start) / 86400`.
- **R4.2** `sustainable = limit / period_days`.
- **R4.3** `used_percent = used / limit * 100`.
- **R4.4** `overall_pace = (used / (now - start in days)) / sustainable * 100`.
- **R4.5** `today_share = (used - day_start_used) / daily_budget * 100`, where
	`daily_budget = (limit - day_start_used) / max(days_remaining, 1)` and
	`days_remaining = (end - utc_midnight(now)) / 86400`.
- **R4.6** Return `None` when the baseline is missing, when
	`used < day_start_used`, when `limit - day_start_used <= 0`, or when
	`days_remaining <= 0`.
- **R4.7** Round to the nearest integer at render time.
- **R4.8** At `used = limit * (now - start) / (end - start)`, the pace is 100%;
	at twice that, 200%.

### Day state

- **R5.1** The state path is `~/.local/share/skynet/quota.json` (DRAFT Q3 A);
	create the directory when missing.
- **R5.2** A missing or corrupt file is empty state.
- **R5.3** On the first successful read of a new UTC day — or when today's
	baseline is missing — set `day_start_used` to the current `used`; usage
	before that read counts as the previous day (DRAFT Q2 A).
- **R5.4** A changed `period_start` on the same day carries the pre-reset day
	spend into the new baseline, so the day share continues rather than
	dropping to zero; on a new day it starts at the current `used`. A
	decreasing `used` without a period change restarts at the current `used`.
- **R5.5** Keep an existing `day_start_used` for the same day.
- **R5.6** Write atomically under a per-directory lock with a process-unique
	temp file, so concurrent watchers cannot corrupt or drop each other's
	state; a write failure is not fatal — the current render keeps the
	baseline, and the next run starts from its first reading.
- **R5.7** The state file is per-machine and untracked.

### Display

- **R6.1** For `width >= 14`, the quota section is one line per configured
	source; every line is at most `width` characters and contains no newline.
	Widths below 14 are out of scope.
- **R6.2** Within each source, try the full form first, then the abbreviated
	form, then that source's fields in the drop order; the acceptance table in
	*Display* is normative.
- **R6.7** The first source's block is right-aligned against `width` with at
	least one space after the title; every other source's line is right-aligned
	against `width`. A wider pane widens the gap, not the block.
- **R6.8** Sources keep the order Go, Cursor, Cursor/other, OpenRouter, and
	each source that has them carries its own `pace` and `today`.
- **R6.3** `absent` sources contribute no line; `unavailable` sources show
	`?` (or `G ?` / `C ?` / `OR ?`).
- **R6.4** When a source is `?`, omit `pace` and `today`; the question-mark
	field alone is that source's contribution.
- **R6.5** The tables and the terminal contract are unchanged; a quota failure
	never removes a table (DRAFT Q8 A).
- **R6.6** `render(rows, now, height=None, width=None, quota=None)` keeps the
	existing signature's behavior when `quota` is `None`.

### Watch

- **R7.1** One-shot reads once before rendering; watch reads at start and at
	most once per 60 seconds.
- **R7.2** Watch redraws when the database changes, the terminal resizes, or
	the quota timer expires.
- **R7.3** The fetch is synchronous with a 3-second timeout; a failed fetch
	does not prevent the render.
- **R7.4** A successful Go read updates the day state in both modes.

### Cursor

Numbered after R8 because the section was added by `Y23C99K`; the existing
rule ids keep their numbers.

- **R9.1** Read `session_message` rows of type `assistant` whose
	`model.providerID` is `cursor`, read-only, with `time_created` in the
	current period.
- **R9.2** The period charge is the sum of `cost` for Cursor models and
	`cost` plus the `$0.25/M` Token Rate on input, output (with reasoning),
	cache-read and cache-write tokens for third-party models. The per-pool
	limits (`cursor_limit`, `other_limit`) and the period end come from
	`quota.json`, rolled by `period_months` or `period_days`. An empty log
	with no configuration is `absent`.
- **R9.3** Split the spend into the pool (`grok`, `composer`, `vega`,
	`default`) and `cursor/other`, each with its own limit, used, pace and
	today.
- **R9.4** Derive today from the messages on the current UTC day, not from a
	baseline taken at the first read; a late first read, a restart or a stale
	baseline cannot change it. Messages that fall in the previous period but on
	the current UTC day are carried across the reset, so `today` stays
	continuous instead of dropping to zero.
- **R9.5** Persist the derived baseline (`used - day_used`, which may be
	negative when a reset carried pre-reset spend into the day) so the state
	file agrees with the meter.
- **R9.6** When Cursor is `ok` it is the source of pace and today; Go is a
	sibling used/limit field.

### Tests and docs

- **R8.1** Tests use `xtest`; no test touches the network or the real
	database. Use a temporary SQLite DB, a temporary state path, and a fake
	`fetch`.
- **R8.2** Test the explicit `User-Agent` on the request.
- **R8.3** Test the pace math at fixed times, including 100% and 200%.
- **R8.4** Test day rollover, a stale `last_seen`, a corrupt state file, a
	changed period and a decreasing meter.
- **R8.5** Test the full-to-abbreviated switch, the drop order, and the width
	sweep 14–120.
- **R8.6** Test credential selection, missing rows, expired tokens, 401/403,
	404 and malformed JSON.
- **R8.7** Add the quota-line contract to `tools/skynet/TERMINAL.md`.
- **R8.8** `xlint` the Markdown and add the suite to `tools/run_tests.py` if it
	is not already covered.

## Decisions

| # | Decision | Answer |
|---|----------|--------|
| Q1 | Auth token handling | A — read-only; `Go ?` on 401; no refresh |
| Q2 | "Today" baseline | A — the first reading of a UTC day is the baseline; pre-read usage counts as the previous day |
| Q3 | State location | A — `~/.local/share/skynet/quota.json` |
| Q4 | Width fallback | B — abbreviate first, then drop |
| Q5 | Free usage | A — internal only; no free field |
| Q6 | OpenRouter day | A — use the API's UTC-day counter |
| Q7 | Quota source | A — provider counters only; Cursor's local `cost` column is the exception (`Y23C99K`) |
| Q8 | API failure | A — `?` for configured-but-unreadable; omit unconfigured |
| Q9 | Code layout | A — keep the quota code in `skynet.py` |
| Q10 | 5-hour and week meters | A — do not show them in the quota line |

## Out of scope

- Token refresh and any write to `opencode.db` (Q1 A).
- Free-usage display; the provider counters already exclude free usage (Q5 A).
- A local-day OpenRouter counter (Q6 A).
- Quota dollars from the local `cost` column, except Cursor (Q7 A, `Y23C99K`).
- The 5-hour and week meters in the quota line (Q10 A).
- A background fetch thread.
- Per-model quota history; the API has no daily history.
- Cursor-agent support; that is the separate ticket `4P4VD3A`.

## Known limits

- The Go endpoint is an internal console API, not a documented public one; a
	path or schema change makes Go `?`, not a crash.
- The access token expires; read-only means the Go field disappears until
	opencode refreshes the token.
- The Go meter has no daily history; a cold start mid-day attributes the
	usage before its first read to the previous day, so `today` starts at 0%
	from that read rather than covering the whole calendar day.
- Cursor's day share covers the messages the local log still holds; a message
	deleted from the log takes its cost out of both the period and the day.
- The Cursor pools are account-wide and the log is opencode-only: usage from
	the Cursor app or CLI is missing, so the local figure is a floor rather
	than the pool. The `$210`/`$40` caps are the account's as measured on
	2026-11-04; a plan change needs `cursor_limit`/`other_limit` updated.
- Cursor's Token Rate is charged on `$0.25/M` for the tokens the message
	records; a model whose Cursor price differs from the local catalog needs a
	per-model correction, not a constant multiplier.
- The Go meter may lag; the day share moves only when the meter does, so it can
	jump in a batch rather than smoothly.
- The Go month meter's actual reset clocktime is mid-day (16:47:40Z); the
	pace and the today budget assume it resets at 00:00Z on that UTC date
	(02:00 local in winter).
- The Go meter is not Zen list price; quota dollars are the meter's unit.
- OpenRouter's counter is a UTC-day, free-models-only counter.
- Free usage has no nominal value in either API; "dollars saved by a
	promotion" is not derivable from these responses.
- The paid period start is `access.startsAt`; a renewal that does not advance
	it would make the overall pace divide by the wrong elapsed time.
