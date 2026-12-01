# Quickstart — Validation

**Feature**: `001-ring-intercom-ha` | **Date**: 2026-12-01

Every check below is runnable by a person who did not write the plan. A check that cannot be
run is not a check. Where a check depends on something outside this repository, that is stated.

Run the halves in order: **Q** (preconditions, before any deployment), then **U** (user story
acceptance, after).

---

## Q — Preconditions and configuration integrity

| # | Check | How | Pass |
|---|---|---|---|
| **Q-01** | Model determined | **Do not rely on `device_info.model`.** For an intercom the Ring integration renders `model` from `RingOther.model`, which is not the `intercom_handset_*` kind string. Primary source: Ring app → Devices → Intercom → device details. Secondary: the `ring-client-api` device `kind` / `deviceType` value, which *is* `intercom_handset_audio` or `intercom_handset_video` | Model is `intercom_handset_audio` or `intercom_handset_video`, recorded in the runbook. A `device_info.model` of "Intercom" or "Unknown Model" is expected and is not a pass |
| **Q-02** | Package parses and config is valid | `ha core check` (or Settings → System → Check configuration) on the target instance | Zero errors. A warning about an unknown service is a failure |
| **Q-03** | Every referenced entity exists | Developer Tools → States; compare against the resolved ids table | Every borrowed id resolves; no id from the forbidden list in `contracts/entity-naming.contract.md` appears |
| **Q-04** | Kill switch resets to off | Set `input_boolean.auto_unlock_enabled` on; restart HA; read the state | `off`. If `on`, the `initial:` key is missing |
| **Q-05** | Timer `remaining` attribute | `state_attr('timer.front_unlock_cooldown','remaining')` in Developer Tools, idle and active | Present and a duration string when active; empty when idle (message must not print "()") |
| **Q-06** | Ring event fires per press, not per transition | Press the intercom button twice in quick succession; watch the event entity | Two events. A single event means the trigger is on a state transition and will drop the second |
| **Q-07** | Audit trail survives restart | Produce one recorded attempt; restart HA; read the record | Record still present. Also confirm recorder retention ≥ 30 days |
| **Q-08** | Exactly one caller of the door button | `rg -n '<DOOR_BUTTON>' ha/` | One hit, inside `scripts/unlock_guarded.yaml`. Any second hit is a contract violation |
| **Q-09** | No delay outside the auto script | `rg -n 'delay:' ha/` | Hits only in `scripts/unlock_guarded.yaml` / `unlock_auto`. A delay in an automation is a violation |
| **Q-10** | Every refusal writes a reason | Walk the reason vocabulary in `data-model.md`; for each, force the branch and read the event | One event with the matching `reason` per branch, including `duplicate_collapsed` and `precondition_lost` |
| **Q-11** | Cooldown is per door | With two doors configured, unlock door A; immediately unlock door B | Door B opens; door A refuses. A shared timer fails this |
| **Q-12** | Single interface language | Read every rendered string in the resident view | No label in a language other than the chosen one. Vendor strings that cannot be changed are listed as accepted limitations (FR-037) |
| **Q-13** | Accessibility | On the wall tablet: tab through the view; measure a button's rendered size; check contrast on the primary controls | Every control keyboard-reachable, ≥44×44 px, WCAG 2.1 AA contrast (FR-038) |

## U — User story acceptance

### U1 — Talk (spec US1)

| # | Check | Pass |
|---|---|---|
| U1-1 | Ring, answer from an HTTPS client | Two-way audio within 3 s of answering |
| U1-2 | Hang up | Session indicator idle within 5 s; client mic released (browser indicator off) |
| U1-3 | Open from a plain-HTTP client | Audio in only; UI states speaking is unavailable; no mic prompt |
| U1-4 | Second client answers during a session | Told "busy"; no second session |
| U1-5 | Close the tab without hanging up | Session released within 60 s |

### U2 — Video (spec US2, video model only)

| # | Check | Pass |
|---|---|---|
| U2-1 | Open the view | Video within 5 s |
| U2-2 | Snapshot | On HA < 2026.10: JPEG produced, session released immediately after. On HA ≥ 2026.10: snapshot control absent with message "snapshots temporarily unavailable" (aiortc#1447); this is a documented limitation, not a failure of the setup |
| U2-3 | Second concurrent viewer | Refused with a visible busy state |
| U2-4 | Audio-only model installed | No video control rendered at all |

### U3 — Manual unlock (spec US3)

| # | Check | Pass |
|---|---|---|
| U3-1 | Resident presses unlock and confirms | Door opens once; record has actor + timestamp + `performed` |
| U3-2 | Resident dismisses the confirmation | No open; record `confirmation_declined` |
| U3-3 | Guest session views the dashboard | No unlock control in the DOM — verify with the element inspector, not by eye |
| U3-4 | Two unlocks within the cooldown | Second refused; remaining time shown; record `cooldown_active` |
| U3-5 | Force the button call to fail (e.g. cloud unreachable) | UI reports failure within 5 s; record `failed/button_failed`; no automatic retry |

### U4 — Auto-unlock (spec US4)

| # | Check | Pass |
|---|---|---|
| U4-1 | Fresh install, kill switch off, ring | No open; record `refused/disabled`; notification sent |
| U4-2 | Kill switch on, inside window, delay 0 | One open |
| U4-3 | Kill switch on, outside window | Notification only; record `refused/outside_schedule` |
| U4-4 | Duplicate ring burst | Exactly one open, exactly one notification; second recorded `duplicate_collapsed` |
| U4-5 | Delay 10 s, disable the kill switch during the delay | No open; record `abandoned/precondition_lost` |
| U4-6 | Restart HA, then ring without touching anything | No open. The kill switch is off (Q-04) and the record says `disabled` |
| U4-7 | Window 22:00–06:00, ring at 23:00 and at 05:00 and at 07:00 | Opens at 23:00 and 05:00; refused at 07:00 |
| U4-8 | Weekday field emptied | Every ring refused (`outside_schedule`), never "all days" |

### U5 — Cascade (spec US5)

| # | Check | Pass |
|---|---|---|
| U5-1 | Door 1 opens, door 2 ringed immediately | Door 2 opens |
| U5-2 | Door 1 re-ringed inside its own cooldown | Refused with its own remaining time; door 2 unaffected |
| U5-3 | Kill switch off | Neither door opens |

### U6 — Observability (spec US6)

| # | Check | Pass |
|---|---|---|
| U6-1 | Status view | Armed state, credential validity, last-unlock outcome, all unambiguous |
| U6-2 | Revoke the Ring refresh token upstream, wait one health interval | Status shows credential failure; alert produced |
| U6-3 | History view over 24 h | Every attempt with timestamp, door, source, outcome, reason |
| U6-4 | Restart, reopen history | Pre-restart attempts still present |
| U6-5 | Run 20 sessions, then inspect the recorder database for audio/video blobs created by this feature | Zero retained media beyond explicitly requested snapshots (FR-035, SC-010) |

---

## What this quickstart does not cover

- The 30-day observation for SC-003 and SC-008. It is a calendar obligation, not a check.
- The Ring cloud's own availability. Checks that depend on it must be run when the cloud is
  reachable, and a failure there is not a configuration failure.
- Intercom battery behaviour over 72 h (the legacy guide's 6.3). It is folded into SC-008's
  observation and is not a runnable check.
