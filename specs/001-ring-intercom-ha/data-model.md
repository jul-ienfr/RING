# Phase 1 — Data Model

**Feature**: `001-ring-intercom-ha` | **Date**: 2026-12-01

The model below is expressed in Home Assistant primitives. It is the single authoritative
description of what state the system keeps; `contracts/ha-package.contract.md` is the
interface, this is the data.

---

## Entity: Intercom

The Ring device. Not owned by this feature — created by the official integration — but this
feature depends on four facts about it.

| Attribute | Source | Notes |
|---|---|---|
| `model` | `device_info.model` or Ring app, recorded manually | `intercom_handset_audio` \| `intercom_handset_video` |
| `door_button` | Ring `button` entity | the only way to open the door (research R1) |
| `ring_event` | Ring `event` entity | fires per ring event, not per state change |
| `battery` | Ring `sensor` (device class battery) | feeds FR-028 low-battery alert |
| `volume_voice`, `volume_mic` | Ring `number` entities | not used by the guard policy |

**Invariants**: exactly one `door_button` per door; `ring_event` is the only ring source
used; a `lock.*` entity is never referenced for an intercom.

## Entity: Door

A physical opening.

| Attribute | Stored as | Notes |
|---|---|---|
| `key` | string, e.g. `front`, `gate`, `building` | prefixes every entity of that door |
| `button_entity` | `button.<ring door button>` | resolved at install |
| `ring_event_entity` | `event.<ring ring event>` | resolved at install |
| `cooldown_timer` | `timer.<key>_unlock_cooldown` | per door (FR-025) |
| `last_unlock_at` | `input_datetime.<key>_last_unlock_at` | survives restart; re-derives cooldown |
| `cooldown_seconds` | shared `input_number.unlock_cooldown_seconds` | default 30, range 0–120 |
| `enabled` | shared `input_boolean.auto_unlock_enabled` | per installation (FR-019) |

**Invariants**: a door's cooldown state never reads another door's timer or timestamp
(FR-025). A door with no resolved `button_entity` is a configuration error (FR-031).

## Entity: Unlock Attempt

A record. This is the audit trail (FR-012/013).

| Field | Type | Notes |
|---|---|---|
| `at` | timestamp | ISO-8601 local |
| `door` | string | door key |
| `source` | enum | `manual` \| `auto` \| `cascade` |
| `actor` | string \| null | HA user display name when the trigger is a person; null for automatic |
| `outcome` | enum | `performed` \| `refused` \| `failed` \| `abandoned` |
| `reason` | string \| null | required when outcome ≠ `performed` |

Reason vocabulary — one value per refusal branch, so the record is queryable:

`disabled`, `outside_schedule`, `cooldown_active`, `confirmation_declined`,
`precondition_lost`, `button_failed`, `duplicate_collapsed`, `not_authorised`.

**Storage**: the HA recorder, on a template/`input_text`-backed event log plus the native
logbook. Retention ≥ 30 days (FR-013) requires that these entities are **not** excluded from
recorder; this is verified by check Q-07 in `quickstart.md`, not assumed (gate condition C4).

## Entity: Media Session

Not stored by this feature. It is the state of the vendor component. This feature depends on
one fact: the component's session binary sensor, which is `on` while a session is held, and
which FR-003 requires to fall within 60 s of a client disconnect.

| Attribute | Source | Notes |
|---|---|---|
| `active` | vendor `binary_sensor.*_live_session` (Path B) / `*_gespraech_aktiv` (Path A) | used to report busy (FR-006) |

**Invariant**: the guard policy never starts a media session, and the media path never opens
a door. The two are connected only through the UI.

## Entity: Guard Policy

The set of preconditions for automatic opening. Evaluated as a pure function.

```
can_open(door, now) -> Ok | Refused(reason)
  if not enabled                      -> Refused(disabled)
  if not in_window(now)               -> Refused(outside_schedule)
  if cooldown_active(door, now)       -> Refused(cooldown_active)
  if not button_available(door)       -> Refused(precondition_lost)
  else                                -> Ok
```

Evaluation order matters and is fixed: `disabled` first, because it is the only reason that
must hold regardless of every other setting (FR-026).

`cooldown_active(door, now)` is:

```
last = max(state(last_unlock_at), timer_restore_point)
return now - last < cooldown_seconds
```

Using `max` of the stored timestamp and the restored timer is what closes the restart gap in
research R5: a timer that expired while HA was down cannot hide an unlock that happened
before the restart.

`in_window(now)` handles windows that cross midnight (FR-020) by evaluating against the
window's own start day, not the current calendar day.

## Entity: Operator

| Role | Can talk | Can view video | Can unlock | Can change policy | Can see audit |
|---|---|---|---|---|---|
| resident | yes | yes | yes, with confirmation | no | own attempts |
| admin | yes | yes | yes, with confirmation | yes | all attempts |
| guest | yes | yes | **no — control not rendered** | no | no |
| kiosk | yes | yes | **no — control not rendered** | no | no |

**Invariant**: the unlock control is not merely disabled for guest/kiosk — it is absent from
the dashboard they load (FR-011). A hidden-but-present control is reachable from the browser.

---

## State transitions

### Manual unlock

```
idle --resident presses unlock--> confirming
confirming --dismiss--> REFUSED(confirmation_declined) --> idle
confirming --confirm--> evaluating
evaluating --Refused(r)--> REFUSED(r) --> idle
evaluating --Ok--> opening
opening --button.press ok--> PERFORMED --> cooldown_started --> idle
opening --button.press err--> FAILED(button_failed) --> idle
```

### Automatic unlock

```
ring_event --arrive--> evaluating
evaluating --Refused(disabled|outside_schedule|cooldown_active)--> REFUSED(r) --> idle
evaluating --Ok--> delaying (delay_seconds)
delaying --delay elapses--> re_evaluating
re_evaluating --Refused(r)--> ABANDONED(precondition_lost) --> idle
re_evaluating --Ok--> opening --> (as manual)
ring_event --arrive while delaying--> REFUSED(duplicate_collapsed) --> (delay continues)
```

### Restart

```
HA stops  --> all timers restored (restore: true); kill switch resets to off (initial: off)
HA starts --> guard policy evaluates disabled -> Refused(disabled) for every ring
```

---

## Relationships

- Intercom 1—* Door (one or two).
- Door 1—* Unlock Attempt.
- Guard Policy 1—1 installation; applies to every Door.
- Operator *—* Door (through unlock attempts).
- Media Session *—1 Intercom; at most one active.
