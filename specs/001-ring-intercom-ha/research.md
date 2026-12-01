# Phase 0 — Research

**Feature**: `001-ring-intercom-ha` | **Date**: 2026-12-01

Every unknown that the plan depends on is resolved here, or marked **UNRESOLVED** with what
would resolve it. A plan does not advance past this phase with an unresolved item that a task
depends on (Constitution, Development Workflow).

---

## R1 — Does a bare `input_boolean` reset to off after a Home Assistant restart?
**Answer: No. It restores its previous state.**

Home Assistant documents: *"By default, a toggle helper restores the state it had before Home
Assistant stopped."* If no saved state exists, it starts off. The `initial:` option is what
overrides this, and it must be set explicitly.

**Consequence**: the legacy claim *"Default: **off** after HA restart until an admin
explicitly turns it on"* is **false for the configuration that ships in this repository**. A
kill switch left `on` survives the restart and auto-unlock resumes unattended. This is a
direct FR-018 / Principle I violation and is corrected by `initial: off` in the contract.

## R2 — How does the official Ring integration expose an intercom's door-open?

**Answer: as a `button` entity, not a `lock`.**

The Ring integration documents four platforms for an intercom: `binary_sensor`, `button`,
`event`, `number`. Door opening is *"intercom to open the door"* exposed as a button. There
is no `lock` platform for an intercom.

**Consequence**: every `lock.unlock` call in the legacy guide — thirteen of them — targets an
entity the integration does not create. A deployment that follows the guide fails at the
first unlock. The unlock action must be `button.press` on the intercom's door button.

## R3 — Is the ding a `binary_sensor` or an `event` entity?

**Answer: an `event` entity. The binary sensor is being replaced.**

The Ring integration states: *"The binary sensor is being replaced with the event entity"*,
and the event entity *"captures events like doorbell rings, motion alerts, and intercom
unlocking"*.

**Consequence**: a `platform: state` trigger with `to: "on"` on `binary_sensor.ring_intercom_ding`
is wrong twice over — an `event` entity has no `on` state, and the legacy `binary_sensor` name
is not guaranteed to exist. A ring must be detected from the event entity's `event_type`.

## R4 — Does a `state` trigger fire on a second ring while the entity is already `on`?

**Answer: No. A state trigger fires on a *transition*.**

If the entity is already in the triggering state and a second ring arrives without an
intervening different state, the trigger does not fire.

**Consequence**: the legacy "cooldown blocked" automation — which shares the same trigger as
the guarded automation — cannot fire for the exact case it exists to report. Duplicate rings
during cooldown are silently dropped, contradicting the legacy validation table which claims
a notification is sent.

## R5 — Is a `condition` inside an automation's `action` sequence valid, and does it abort?

**Answer: Yes, and yes.** A condition in an action sequence stops the run when false.

**Consequence**: the "re-check after delay" pattern in the legacy guide does work as claimed
for *preventing* the unlock. But it produces no record of the abandonment, which violates
FR-012/FR-024: the unlock is refused and nothing is written.

## R6 — Does `mode: single` drop a re-trigger that arrives during the delay?

**Answer: Yes, it is ignored with no trace.**

`mode: single` ignores a new trigger while the automation is still running. The legacy
guarded automation contains a `delay:` in its action, so it is "running" for the whole
pre-open delay. A ring arriving in that window is discarded by the automation engine before
any condition or log line executes.

**Consequence**: another silent audit gap, and it also means the cooldown-blocked
notification cannot fire during the delay. The corrected design records the collapse
explicitly (`duplicate_collapsed`).

## R7 — Does a `timer` restore across restart, and what is its `remaining` attribute?

**Answer: `timer` supports `restore:` (default `true`). Active/paused timers are restored.**
A timer that expires while HA is offline does **not** fire `timer.finished` after startup.
The `remaining` attribute is **UNVERIFIED** — see R11.

**Consequence**: a cooldown that ran out during a restart is not re-applied — so a ring
immediately after startup is not blocked by the unlock that happened just before the restart.
The corrected model stores `last_unlock_at` and derives the cooldown from
`max(timer_restore_point, last_unlock_at)` so the gap closes.

## R8 — Does the Ring integration expose a model attribute for detection?

**Answer: Not a usable one. `device_info.model` is the wrong field.**

Home Assistant's Ring `entity.py` builds `DeviceInfo(model=device.model, ...)`. For an
intercom that device is a `RingOther`, and the `model` it exposes is not the
`intercom_handset_*` kind string — the kind strings live in `RingDeviceType`
(`intercom_handset_audio`, `intercom_handset_video`) and are surfaced as `deviceType` /
`kind`, not as `model`. A `RingCamera`'s `model` comes from `RingCameraModel[kind]`, a
lookup table that has no entry for either intercom kind and therefore falls back to
`'Unknown Model'`.

**Consequence**: a detection step that reads `device_info.model` and expects
`intercom_handset_audio` will never pass. Model detection cannot depend on that field. FR-033
requires a recorded determination with the Ring app as the primary source and the API `kind`
as a secondary (research U1). Marked **UNRESOLVED — verify at install** (quickstart Q-01).

## R9 — Do the referenced GitHub projects exist, and at what versions?

Verified against the GitHub API on 2026-12-01.

| Project | Stars | Last push | Release | Legacy guide says |
|---|---|---|---|---|
| `SysriX/ring_intercom_talk_ha_integration` | 1 | 2026-11-14 | `v0.1.0` (2026-11-13) | 1 ★, updated 2026-11-27, v0.1.0 — ★ ✓, date is the repo-updated date, not push |
| `SysriX/ring_intercom_talk_ha_card` | 0 | 2026-11-14 | `v1.0.0` (2026-11-13) | "–" ★, updated 2026-11-27 — **a release exists** (`v1.0.0`), contrary to the first pass of this review |
| `endrius84/ha-ring-intercom-dashboard-2way-audio` | 3 | 2026-10-12 | **none** | **2 ★**, 2026-11-15 — ★ and date both wrong |
| `cmos486/ring-intercom-video` | 21 | 2026-11-08 | `v0.6.0b4` **prerelease** | 21 ★ ✓, "v0.6.0b4 (Nov 2026)" ✓, prerelease **not mentioned** |
| `cmos486/ring-intercom-video-card` | 7 | 2026-11-09 | `v1.2.3` stable / `v1.3.2` prerelease | 7 ★ ✓ — releases exist; the guide names none |
| `mzat-dev/ring-intercom-auto-unlock` | 4 | 2026-08-18 | **none** | 4 ★ ✓ |

Ecosystem: `go2rtc` latest `v1.10.0` (2026-11-29); `ring-client-api` latest `14.3.0`.

**Consequence**: only one of six projects (`endrius84`) has no release at all; `mzat-dev` has
none either. The two companion cards **do** have releases (`v1.0.0`, `v1.2.3` stable /
`v1.3.2` prerelease), so they are pinned by tag, not by commit. The only released media
component is a beta. The legacy guide names none of these versions.

## R10 — What does the legacy guide's own effort arithmetic produce?

Recomputed from its step tables:

| Scope | Header sum | Step-level sum | Guide claims |
|---|---|---|---|
| MVP (0–3, Path A) | 9–18 h | 7.2–13.2 h | 9–22 h |
| MVP (0–3, Path B) | 11–20 h | — | 9–22 h |
| Full (0–7, Path A + D1) | 17–36 h | 17.6–33.7 h | 15–38 h |
| Full (0–7, no Phase 4) | 15–30 h | — | 15–38 h |

The guide's 22 h upper MVP bound matches no combination. Its 15 h lower full bound matches
only the no-Phase-4 header sum. The Path D1 table is also duplicated verbatim (ten rows for
five steps).

**Consequence**: the totals are decorative. `tasks.md` does not carry hour estimates.

## R11 — Is `state_attr('timer.auto_unlock_cooldown', 'remaining')` safe in a notification?

**Answer: UNVERIFIED.** The timer's public documentation lists its states (`idle`, `active`,
`paused`) and its `restore` behaviour but does not publish an attribute table. Whether
`remaining` exists, its type, and whether it is populated while idle are all unconfirmed.

**Consequence**: the legacy message renders `({{ ... }} remaining)`, which is correct only if
the attribute exists and is non-empty. It is treated as **unverified** and checked at install
(quickstart **Q-05**). The notification must degrade to a generic message when the value is
empty rather than printing `() remaining`. This is cosmetic; it is not the defect. The defect
is R4 — the automation cannot fire in the case it describes.

## R12 — Do the internal documentation links resolve?

Measured over every `.md` in the repository:

- `#guarded-auto-unlock-flow` is a **broken anchor** in the guide's own table of contents
  (line 42) and in `docs/03`, because the heading uses U+2011 NON-BREAKING HYPHEN
  (`Auto‑Unlock`), which GitHub strips rather than converting to a hyphen. The real slug is
  `guarded-autounlock-flow`.
- `docs/overview.md` links to `Ring_Intercom_Home_Assistant_Documentation.md` with a path
  relative to `docs/`, so it points at `docs/Ring_Intercom_Home_Assistant_Documentation.md`,
  which does not exist.
- `docs/overview.md` is linked from no index — it is an orphan that duplicates
  `docs/01-overview.md` with different content.
- U+2011 NON-BREAKING HYPHEN appears on 21 lines of the guide (42, 769, 773, 777, 779, 781,
  783–786, 794, 796, 806, 1070, 1074, 1079, 1083, 1092–1094, 1096) and 18 lines of
  `docs/overview.md` (6, 7, 10, 16–18, 20, 22–27, 30, 37–39, 43). It breaks anchors and
  breaks copy-paste into YAML, where it is not a hyphen.

**Consequence**: the documentation set cannot be navigated reliably. It is replaced by
pointers into `specs/` (Principle II).

## R13 — Are the HA package's cascade automations runnable?

**Answer: No.**

The package defines `timer.auto_unlock_cooldown` only. The cascade automations reference
`timer.auto_unlock_cooldown_gate` and `timer.auto_unlock_cooldown_building`, which are defined
nowhere. Additionally the file contains Markdown fences from line 127, so it does not parse
at all.

**Consequence**: FR-031 (referenced entities must exist) is violated twice.

## R14 — Is the on-demand snapshot achievable on the pinned stack?

**Answer: No, on Home Assistant 2026.10 and later.**

The `cmos486/ring-intercom-video` README, at tag `v0.6.0b4` (the only release, and a
prerelease), states:

> ⚠️ **Home Assistant 2026.10+: snapshots are temporarily unavailable.** Server-side snapshots
> use `aiortc`, whose latest release (1.15.0) requires PyAV < 18, while HA 2026.10 ships PyAV 19.

Live view and two-way audio are unaffected. Snapshots return when `aiortc` publishes a release
supporting PyAV 19 ([aiortc#1447](https://github.com/aiortc/aiortc/pull/1447)).

The same README adds a second constraint even on older HA: *"while you have a live view open,
snapshots serve the last cached image"* — a fresh still requires `camera.snapshot` with **no
client viewing the camera**, and a wallpanel that keeps the card open permanently blocks it.

**Consequence**: FR-005 (on-demand snapshot) is **conditional on HA < 2026.10** and on no
active viewer. The plan records this as a limitation on the dependency row; US2's snapshot
scenario and check U2-2 are conditional. An implementer on current HA must not attempt
snapshot; the control is absent with a stated reason. The legacy guide is silent on both
constraints and would send a reader into a vendor bug.

## R15 — Does the legacy corpus localise consistently?

**Answer: No. It mixes three languages.**

German vendor entity names (`camera.<name>_gegensprechen`, `binary_sensor.<name>_gesprach_aktiv`
and the human label `Gespräch aktiv` — the entity id transliterates the umlaut, the label does
not), French card labels at guide:652 (`Répondre`, `Raccrocher`, `Ouvrir porte`), and English
prose throughout.

**Consequence**: FR-037 makes interface language an install-time choice and forbids mixing.
Q-12 checks it.

---

## Consolidated decisions

| # | Decision | Source |
|---|---|---|
| D1 | Unlock = `button.press` on the Ring intercom door button | R2 |
| D2 | Ring detection = `event` entity `event_type`, not a state transition | R3, R4 |
| D3 | Kill switch carries `initial: off` explicitly | R1 |
| D4 | Cooldown derived from `max(timer, last_unlock_at)` | R7 |
| D5 | Every refusal writes a record before aborting | R5, R6 |
| D6 | Duplicate rings are collapsed and recorded, never silently dropped | R6 |
| D7 | All community components pinned to a tag or commit | R9 |
| D8 | No hour estimates in the task list | R10 |
| D9 | `docs/` becomes pointers; legacy guide frozen | R12, Principle II |

## Unresolved

| # | Item | Blocks | Resolution |
|---|---|---|---|
| U1 | Whether `device_info.model` carries the intercom model string — **it does not** (R8); the API `kind` does | FR-033 automation assist only | quickstart Q-01; Ring app primary, `kind` secondary |
| U2 | ~~Whether the cards have stable commit SHAs~~ **Resolved** — both have releases; pin by tag | — | T027, T037 |
| U3 | Exact Ring refresh-token rotation contract | nothing — design is rotation-agnostic | FR-028 alerts on auth failure |
| U4 | Whether recorder retention on the target install is ≥ 30 days | FR-013 | quickstart Q-07 |
