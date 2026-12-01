# 06. Configuration Reference

> **SUPERSEDED — historical record.**
>
> This summary is kept for reference only. The authoritative material is in `specs/`.
> It contains defects documented in [analyze.md](../specs/001-ring-intercom-ha/analyze.md)
> and is not updated to match reality. Do not implement from it.


## HA Package Structure

The project uses a `packages/` directory for HA configuration:

```
config/
  packages/
    ring_intercom.yaml    # Auto-unlock helpers, timers, automation
```

## Entities

### Input Boolean (Kill Switch)

| Entity | Type | Default | Purpose |
|--------|------|---------|---------|
| `input_boolean.auto_unlock_enabled` | input_boolean | off | Master kill switch for auto-unlock |

### Input Numbers (Configuration)

| Entity | Type | Range | Default | Purpose |
|--------|------|-------|---------|---------|
| `input_number.auto_unlock_delay_seconds` | input_number | 0–30 | 0 | Pre-open delay (0 = near-instant) |
| `input_number.auto_unlock_cooldown_seconds` | input_number | 0–120 | 30 | Cooldown between unlocks |

### Timers

| Entity | Type | Purpose |
|--------|------|---------|
| `timer.auto_unlock_cooldown` | timer | Tracks active cooldown period |
| `timer.auto_unlock_cooldown_gate` | timer | Gate-specific cooldown (cascade) |
| `timer.auto_unlock_cooldown_building` | timer | Building-specific cooldown (cascade) |

### Automations

| Automation ID | Purpose |
|---------------|---------|
| `auto_unlock_guarded` | Main guarded auto-unlock during schedule |
| `auto_unlock_cooldown_blocked` | Notify when ring blocked by cooldown |
| `auto_unlock_gate` | Gate unlock (cascade Option B) |
| `auto_unlock_building` | Building unlock (cascade Option B) |

## Configuration Pattern

All unlocks follow the **guarded pattern**:

1. **Kill switch** must be on
2. **Schedule window** must be active (Mon–Fri 08:00–20:00)
3. **Cooldown** must be idle (not active)
4. **Pre-open delay** (0s = near-instant)
5. **Re-check guards** after delay
6. **Unlock** the door
7. **Start cooldown timer**
8. **Audit notification**

## Fail-Closed Behavior

- Default: auto-unlock **off**
- Kill switch must be explicitly enabled
- Schedule must be explicitly configured
- Cooldown must be explicitly set (no infinite unlocks)
- Every unlock generates a notification
- Blocked unlocks generate notifications with reason

## Secret Management

- Ring refresh tokens: store as environment variables or HA secrets, never in Git
- HA tokens: use HA secrets or environment variables
- Rotate tokens if exposed during setup
- `==` in tokens must be URL-encoded as `%3D%3D`

## Source

[Ring Intercom Integration Guide, Setup Requirements](../Ring_Intercom_Home_Assistant_Documentation.md#setup-requirements-across-projects)