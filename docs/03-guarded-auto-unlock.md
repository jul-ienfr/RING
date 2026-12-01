# 03. Guarded Auto-Unlock Flow

> **SUPERSEDED — historical record.**
>
> This summary is kept for reference only. The authoritative material is in `specs/`.
> It contains defects documented in [analyze.md](../specs/001-ring-intercom-ha/analyze.md)
> and is not updated to match reality. Do not implement from it.


**Auto-unlock is integrated from Phase 3 onward** (not an add-on later). The flow follows a conservative guardrail pattern: confirmation → rate limit → scheduled window → configurable pre-open delay → configurable cooldown → kill switch → audit logging.

## Overview

The system is designed to work with **one door or two doors in cascade** (e.g. street gate + building door) by tuning the cooldown to the walking time between them.

## Guardrails

### 1. Confirmation on every manual unlock
Even after auto-unlock is enabled, a single tap on the unlock button still requires HA confirmation dialog.

### 2. Rate-limit / cooldown guard
Any unlock (manual or auto) starts a configurable cooldown timer. During the cooldown, duplicate rings produce a notification only; no second unlock.

### 3. Kill switch
An `input_boolean.auto_unlock_enabled` toggle, visible only in the admin UI, can instantly disable auto-unlock. Default: **off** after HA restart until an admin explicitly turns it on.

### 4. Schedule window
Auto-unlock only active during configured time windows (e.g. Mon–Fri 08:00–20:00).

### 5. Configurable pre-open delay
0s for near-instant, or 2-5s for a more human feel. Default: **0** (near-instant).

### 6. Audit logging
Every unlock attempt (successful or blocked) generates a notification with timestamp, source (manual/auto/schedule), and user who triggered it (if known).

### 7. Cascade support
The cooldown timer resets independently for each unlock event. If a second ring occurs after the cooldown has fully elapsed, a new unlock can proceed.

## Topology Tuning

| Topology | Typical behavior | Recommended pre-open delay | Recommended cooldown | Notes |
|---|---|---|---|---|
| **Single door / gate** | One ring → one unlock | 0s (near-instant) or 2–5s for a human feel | 30–60s | Longer cooldown prevents accidental double-unlocks from duplicate ding events or repeated button presses. |
| **Two doors in cascade** (e.g. street gate then building door) | Ring 1 → unlock door 1 → walk to door 2 → ring 2 → unlock door 2 | 0s (near-instant) recommended | Per-door cooldown: 15–30s (short enough to not block normal passage, long enough to dedupe). If both doors share a single ding/lock flow, use a single cooldown tuned to walking time minus margin. | Cooldown must be **short enough** that it expires before the second legitimate ring on the same door, but still present to prevent duplicate-unlock events. For two distinct ding sources, use **separate cooldown timers per door** so gate cooldown never blocks the building door. |
| **Two independent doors** (separate intercoms/locks) | Each door has its own ding/unlock flow | 0s | 30s per door | Use separate automations, timers, and cooldown helpers per door/lock so one door's cooldown does not block the other. |

## Cascade Tuning Example

If it typically takes ~20s to walk from gate to building door, set `auto_unlock_cooldown_seconds` to `15` and keep `auto_unlock_delay_seconds` at `0`. This gives a ~5s margin: gate opens immediately, cooldown runs for 15s, user reaches the second door and rings around T+20s, cooldown has expired, second door opens immediately.

## Important

Do not set cooldown to `0` in production unless you have another deduplication guard. Ring devices can emit duplicate ding events for a single press; a zero cooldown can cause double-unlocks.

## Two-Door Cascade Variant

Use **Option B** — separate automations and **separate cooldown timers per door** so door 1's cooldown never blocks door 2. Share the same kill switch and schedule.

### Configuration

```yaml
# Example: two locks behind sequential rings.
# Adjust entity IDs, cooldown, and delay to your setup.

input_boolean:
  auto_unlock_enabled:
    name: "Auto-unlock enabled"

input_number:
  auto_unlock_delay_seconds:
    name: "Auto-unlock pre-open delay"
    min: 0
    max: 30
    step: 1
    initial: 0        # near-instant
    unit_of_measurement: "s"
  auto_unlock_cooldown_seconds:
    name: "Auto-unlock cooldown"
    min: 0
    max: 120
    step: 1
    initial: 15       # tune to walking time between doors
    unit_of_measurement: "s"

timer:
  auto_unlock_cooldown:
    name: "Auto-unlock cooldown timer"
    duration: "00:00:15"

# Option A — same intercom/button triggers both doors in sequence (rare).
# Use only if your hardware exposes two lock entities behind the same ding.
# Usually you want Option B instead.
#
# Option B — two separate ding sources / locks, independent cooldowns.
# Recommended when gate and building door are distinct Ring/intercom devices.
automation:
  - alias: "Auto-unlock — Gate (door 1)"
    id: auto_unlock_gate
    mode: single
    trigger:
      - platform: state
        entity_id: binary_sensor.gate_ding
        to: "on"
    condition:
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      - condition: time
        after: "08:00:00"
        before: "20:00:00"
      - condition: state
        entity_id: timer.auto_unlock_cooldown_gate
        state: "idle"
    action:
      - delay:
          seconds: "{{ states('input_number.auto_unlock_delay_seconds') | int(0) }}"
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      - condition: state
        entity_id: timer.auto_unlock_cooldown_gate
        state: "idle"
      - service: lock.unlock
        target:
          entity_id: lock.gate
      - service: timer.start
        target:
          entity_id: timer.auto_unlock_cooldown_gate
        data:
          duration:
            seconds: "{{ states('input_number.auto_unlock_cooldown_seconds') | int(15) }}"

  - alias: "Auto-unlock — Building door (door 2)"
    id: auto_unlock_building
    mode: single
    trigger:
      - platform: state
        entity_id: binary_sensor.building_door_ding
        to: "on"
    condition:
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      - condition: time
        after: "08:00:00"
        before: "20:00:00"
      - condition: state
        entity_id: timer.auto_unlock_cooldown_building
        state: "idle"
    action:
      - delay:
          seconds: "{{ states('input_number.auto_unlock_delay_seconds') | int(0) }}"
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      - condition: state
        entity_id: timer.auto_unlock_cooldown_building
        state: "idle"
      - service: lock.unlock
        target:
          entity_id: lock.building_door
      - service: timer.start
        target:
          entity_id: timer.auto_unlock_cooldown_building
        data:
          duration:
            seconds: "{{ states('input_number.auto_unlock_cooldown_seconds') | int(15) }}"
```

## Validation

| Test case | Expected behavior |
|---|---|
| Ring inside schedule, kill switch ON, delay = 0s | Near-instant unlock |
| Ring inside schedule, kill switch ON, delay = 5s | Unlock after configured 5s delay |
| Ring outside schedule, kill switch ON | Notification only; no unlock |
| Ring inside schedule, kill switch OFF | Notification only; no unlock |
| Duplicate ring during cooldown | No second unlock; "cooldown blocked" notification sent |
| Manual unlock during cooldown | No second unlock; rate-limit active |
| **Cascade (2 doors)**: ring door 1 → unlock → cooldown expires → ring door 2 | Door 2 unlocks normally after cooldown elapsed |
| **Cascade (2 doors)**: ring door 2 before cooldown expires | Blocked by cooldown; user notified with remaining time; retry after cooldown |
| **Single door**: second ring 10s after unlock, cooldown = 30s | Blocked; no double-unlock |
| Admin disables kill switch mid-process (during delay) | Re-check after delay prevents unlock; no unlock performed |

## Source

[Ring Intercom Integration Guide, Guarded Auto-Unlock Flow](../Ring_Intercom_Home_Assistant_Documentation.md#guarded-auto-unlock-flow)