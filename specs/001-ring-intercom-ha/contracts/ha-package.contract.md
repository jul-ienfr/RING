# Contract — `ha/packages/ring_intercom.yaml`

**Feature**: `001-ring-intercom-ha` | **Version**: 1.0.0

This contract is the public surface of the guard package. Anything not listed here is
private. A change to a name in this contract is a breaking change for every dashboard,
script and automation that consumes it.

---

## Preconditions

1. The file MUST parse as a single YAML document. `hass --script check_config` MUST pass.
2. Every entity referenced MUST exist on the target instance. `check_config` MUST be run
   before the package is loaded, and the instance MUST be restarted or reloaded and its
   entity states inspected (Constitution, Additional Constraints).
3. The Ring integration MUST be configured and the intercom MUST expose a door `button` and
   a ring `event` entity. Their ids are recorded in `secrets`-adjacent config, not invented.

## Required inputs (resolved at install, recorded in `quickstart.md`)

| Name | Meaning | Example |
|---|---|---|
| `<DOOR_KEY>` | short door identifier | `front`, `gate`, `building` |
| `<DOOR_BUTTON>` | Ring intercom door `button` entity | `button.front_door_open` |
| `<RING_EVENT>` | Ring ring `event` entity | `event.front_door_ding` |
| `<DOOR_LABEL>` | human label | `Front door` |

The contract uses `front` as the worked example. A second door is added by repeating every
`<key>`-suffixed entity with its own key — nothing is shared except the policy inputs below.

---

## Exported entities

### Kill switch (FR-018, FR-019, FR-026)

```yaml
input_boolean:
  auto_unlock_enabled:
    name: "Auto-unlock enabled"
    icon: mdi:lock-open-check
    initial: off          # REQUIRED — see research R1
```

**Contract**: after any restart of Home Assistant, `input_boolean.auto_unlock_enabled` is
`off`, regardless of its state before the restart. This is the only guardrail whose failure
is unrecoverable, so it is set explicitly rather than relying on a default.

### Policy inputs

```yaml
input_number:
  unlock_cooldown_seconds:
    name: "Unlock cooldown"
    min: 0
    max: 120
    step: 1
    initial: 30
    unit_of_measurement: "s"
    mode: slider
    icon: mdi:timer-sand

  auto_unlock_delay_seconds:
    name: "Auto-unlock pre-open delay"
    min: 0
    max: 30
    step: 1
    initial: 0
    unit_of_measurement: "s"
    mode: slider
    icon: mdi:timer-outline

input_datetime:
  auto_unlock_window_start:
    name: "Auto-unlock window start"
    has_date: false
    has_time: true

  auto_unlock_window_end:
    name: "Auto-unlock window end"
    has_date: false
    has_time: true

input_text:
  auto_unlock_weekdays:
    name: "Auto-unlock weekdays"
    max: 32
    initial: "mon,tue,wed,thu,fri"
```

**Contract**:

- `unlock_cooldown_seconds` applies per door. `0` is permitted by the range but is rejected at
  evaluation time with `cooldown_active` never occurring — the UI MUST warn when it is 0.
- `auto_unlock_window_start == auto_unlock_window_end` means a 24-hour window. A start later
  than end means the window crosses midnight (FR-020). Both are valid.
- `auto_unlock_weekdays` is a comma-separated list of `mon`…`sun`. An empty or unparseable
  value MUST be treated as "no days" (fail closed), never as "all days".

### Per-door state

```yaml
timer:
  front_unlock_cooldown:
    name: "Front door unlock cooldown"
    duration: "00:00:30"
    restore: true

input_datetime:
  front_last_unlock_at:
    name: "Front door last unlock"
    has_date: true
    has_time: true
```

**Contract**: the timer's configured duration is a placeholder; the effective duration is
passed to `timer.start` at runtime from `unlock_cooldown_seconds`. The timer is **not** the
authority on cooldown — `front_last_unlock_at` is, and cooldown is
`now - max(timer_restore_point, front_last_unlock_at) < unlock_cooldown_seconds` (research R7).

### Derived state (status view, FR-027)

```yaml
template:
  - binary_sensor:
      - name: "Auto-unlock armed"
        unique_id: auto_unlock_armed
        state: >-
          {{ is_state('input_boolean.auto_unlock_enabled', 'on') }}
```

`template` sensors are read-only exports. They MUST NOT be used as inputs to the policy.

---

## Exported services

### `script.unlock_front`

The **only** code path that presses the door button.

**Inputs**:

| Input | Required | Values | Meaning |
|---|---|---|---|
| `source` | yes | `manual` \| `auto` \| `cascade` | recorded verbatim |
| `confirmed` | no | `true` \| `false` | `false` aborts with `confirmation_declined` |

**Behaviour** (normative):

1. Evaluate the guard policy for `front` at the current instant.
2. If refused, record `Unlock Attempt{outcome: refused, reason}` and stop. No button press.
3. If `source == manual` and `confirmed != true`, record `confirmation_declined` and stop.
4. Press `<DOOR_BUTTON>`.
5. On success: record `performed`, set `front_last_unlock_at` to now, start
   `timer.front_unlock_cooldown` for `unlock_cooldown_seconds`.
6. On failure: record `failed/button_failed`. Do **not** retry (FR-016).

**Contract**: no other script, automation or dashboard may call `<DOOR_BUTTON>` directly.
A dashboard button that calls the button entity is a contract violation.

### `script.unlock_auto`

**Inputs**: `door` (door key).

**Behaviour** (normative):

1. Record arrival. Evaluate policy. If refused → record and stop.
2. Wait `auto_unlock_delay_seconds`.
3. **Re-evaluate the full policy.** If refused → record `abandoned/precondition_lost` and stop.
4. Delegate to `script.unlock_front` with `source: auto`.

**Contract**: step 3 is mandatory. A delay without re-evaluation is a violation of FR-022.

---

## Exported automations

| id | Trigger | Contract |
|---|---|---|
| `ring_intercom_ring_front` | `event` entity `event_type` matching a ring | Calls `script.unlock_auto` for `front`; records the ring even when auto-unlock is disabled (FR-029) |
| `ring_intercom_ring_front_answered` | media session becomes active | Records the ring as answered (FR-029) |
| `ring_intercom_health` | periodic, 15 min | Alerts when credentials invalid, battery low, media stack unreachable (FR-028) |

**Contract**: automations MUST NOT contain a `delay` that outlives a re-check. All delays
live inside `script.unlock_auto`, which re-evaluates afterwards. No automation may be
`mode: single` when it must record a collapse — the script records it instead (research R6).

---

## Exported events

`ring_intercom_unlock` — fired on every recorded attempt, with the `Unlock Attempt` fields as
`event_data`. This is what the audit view and any external consumer read. It is the stable
integration point; the recorder row is an implementation detail.

---

## Invariants (testable)

| # | Invariant | Test |
|---|---|---|
| I1 | The package parses and `check_config` passes | Q-02 |
| I2 | Every referenced entity exists | Q-03 |
| I3 | The kill switch is `off` after restart | Q-04 |
| I4 | `unlock_front` is the only caller of `<DOOR_BUTTON>` | Q-08 (grep) |
| I5 | No `delay` exists outside `script.unlock_auto` | Q-09 (grep) |
| I6 | Every refusal branch emits an event with a reason | Q-10 |
| I7 | Cooldown is per door | Q-11 |
| I8 | The audit trail survives restart | Q-07 |
