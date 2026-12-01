# Contract — Entity Naming and Registry

**Feature**: `001-ring-intercom-ha` | **Version**: 1.0.0

Entity ids are a public interface. Dashboards, scripts, automations, notification actions and
this repository's own documentation all bind to them. A rename is a breaking change.

---

## Rules

1. **Owned entities** (created by this feature) are named `<key>_<noun>` for per-door state
   and `<noun>` for installation-wide state. Installation-wide entities never carry a door key.
2. **Borrowed entities** (created by the Ring integration or a media component) are never
   renamed. Their ids are read from the registry at install and recorded. They are never
   assumed, and never copied from a document into YAML without a registry check.
3. A borrowed id is resolved **once**, at install, into a single place. It is not repeated as
   a literal in several files that can drift apart.
4. Placeholders in this repository are written `<DOOR_BUTTON>` / `<RING_EVENT>`. A literal like
   `button.front_door_open` is an **example**, never a guarantee.

---

## Owned entities

| Entity | Kind | Scope | Purpose |
|---|---|---|---|
| `input_boolean.auto_unlock_enabled` | helper | installation | kill switch, `initial: off` |
| `input_number.unlock_cooldown_seconds` | helper | installation | per-door cooldown duration |
| `input_number.auto_unlock_delay_seconds` | helper | installation | pre-open delay |
| `input_datetime.auto_unlock_window_start` | helper | installation | schedule start |
| `input_datetime.auto_unlock_window_end` | helper | installation | schedule end |
| `input_text.auto_unlock_weekdays` | helper | installation | weekday set |
| `timer.<key>_unlock_cooldown` | helper | per door | cooldown gate |
| `input_datetime.<key>_last_unlock_at` | helper | per door | cooldown authority |
| `binary_sensor.auto_unlock_armed` | template | installation | status view |
| `sensor.last_unlock_summary` | template | installation | status view |

## Borrowed entities (resolved at install)

| Role | Platform | Example only | Resolved by |
|---|---|---|---|
| door open | `button` | `button.front_door_open` | registry read — quickstart Q-03 |
| ring | `event` | `event.front_door_ding` | registry read — quickstart Q-03 |
| battery | `sensor` (device class battery) | `sensor.front_door_battery` | registry read |
| session | `binary_sensor` (`<device>_live_session`, with `session_count`) | `binary_sensor.front_entrance_live_session` | cmos486 README — Path B only |
| volume (voice) | `number` | `number.front_door_voice_volume` | registry read |
| volume (mic) | `number` | `number.front_door_microphone_volume` | registry read |

## Explicitly forbidden references

These appear in the legacy guide and MUST NOT appear in any artifact of this feature. Each is
listed with the evidence for why it is wrong.

| Forbidden | Evidence |
|---|---|
| `lock.unlock` on an intercom | The Ring integration exposes intercom door-open as a **`button`**, not a `lock`. Thirteen `lock.unlock` occurrences in the guide target an entity that does not exist. |
| `lock.front_door`, `lock.gate`, `lock.building_door`, `lock.intercom` | Same — no `lock` platform for an intercom |
| `binary_sensor.ring_intercom_ding` with `to: "on"` | Ring's ding is an `event` entity; the binary sensor is deprecated. An event entity has no `on` state, so the trigger never fires. |
| `binary_sensor.gate_ding`, `binary_sensor.building_door_ding` | Invented ids; not resolved from any registry |
| `timer.auto_unlock_cooldown_gate`, `timer.auto_unlock_cooldown_building` | Referenced by the cascade automations and defined nowhere |
| `ring_auto_unlock.open_door` | No such service exists in any pinned dependency |
| `notifications.unlock_events` | Not a Home Assistant concept. The audit surface is the `ring_intercom_unlock` event. |
| `input_text.unlock_code` compared to a literal | The code becomes plain entity state: visible in the UI, written to the recorder, present in history, and readable by any user who can see the entity. This is not an access-control mechanism. |

## Naming decision

Per-door state carries the door key. This makes independent per-door cooldown (FR-025)
checkable by inspection: a reviewer sees that `gate`'s automation touches only `timer.gate_*`
and `input_datetime.gate_*`. A shared name is a defect, not a shortcut.
