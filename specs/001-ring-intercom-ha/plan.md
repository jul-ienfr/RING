# Implementation Plan: Ring Intercom — Home Assistant Doorbell, Talk and Guarded Unlock

**Branch**: `001-ring-intercom-ha` | **Date**: 2026-12-01 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-ring-intercom-ha/spec.md`

**Note**: This plan replaces the phase-runbook structure of
`Ring_Intercom_Home_Assistant_Documentation.md`. That document is retained unedited as a
historical record; where it conflicts with this plan, this plan wins (Constitution,
Governance).

---

## Summary

Deliver four capabilities against a Ring Intercom through Home Assistant: two-way audio,
live video plus on-demand snapshot for the video model, a deliberate and audited manual
unlock, and an off-by-default scheduled auto-unlock gated by a kill switch. A fifth
capability, cascade across two doors, is a per-door cooldown variant of the fourth.

The technical shape is: the official Ring integration supplies authentication, device
identity, ring events and the door-open action. One community component supplies the media
path (chosen by detected model). One HA package supplies the guard policy as a set of
helpers, a cooldown timer per door, and automations. A status view exposes armed state,
credential health and recent unlock records.

The single largest change from the legacy plan is that the guard policy is **implemented
once, as data**, and every guardrail is bound to a named test. The legacy package failed to
parse and implemented roughly half of the guardrails it claimed.

---

## Technical Context

**Language/Version**: YAML (Home Assistant packages and dashboards); Python 3.11+ only if a
custom component is forked; JavaScript only inside the vendor Lovelace card (not authored
here).

**Primary Dependencies**:

| Dependency | Version | Role | Pinning policy |
|---|---|---|---|
| Home Assistant | 2025.1 minimum. **The exact version is pinned at install, recorded in `quickstart.md` "Environment", and must not change during implementation.** Verified against the running instance, not assumed | runtime | recorded before T006 |
| Official `ring` integration | bundled with HA | auth, device, ring event, door button | follows HA version |
| Ring `<DOOR_BUTTON>` | `button` platform, `open_door` key | opens the door | resolved from registry (Q-03) |
| Ring `<RING_EVENT>` | `event` platform, `ding` key, event type `ring` | signals a ring | resolved from registry (Q-03) |
| `SysriX/ring_intercom_talk_ha_integration` | `v0.1.0` (2026-11-13) | Path A: audio talk | exact tag, experimental upstream |
| `SysriX/ring_intercom_talk_ha_card` | `v1.0.0` (2026-11-13) | Path A: UI card | exact tag |
| `cmos486/ring-intercom-video` | `v0.6.0b4` (2026-11-08, **prerelease**) | Path B: video + snapshot | exact tag, prerelease. **Snapshot unavailable on HA ≥ 2026.10** (aiortc#1447) — see research R14 |
| `cmos486/ring-intercom-video-card` | `v1.2.3` (2026-09-18) stable / `v1.3.2` prerelease | Path B: UI card | exact tag (prerelease ok for Path B) |
| `AlexxIT/go2rtc` | `v1.10.0` (2026-11-29) | Path C only | exact tag |
| `ring-client-api` | `14.3.0` | token generation, Path C/D | exact version |
| `tsightler/ring-mqtt` | latest at install | Path C events only | pinned at install — **Path C is not tasked** (see `tasks.md` "Explicitly not carried forward"); the row is retained for completeness only |

**Storage**: Home Assistant recorder for unlock history (FR-013, 30 days). Ring refresh token
in `secrets.yaml` or environment — never in a package, dashboard or repository (FR-032).

**Testing**: `hass --script check_config` on the target instance before every load (FR-030);
template and condition unit checks via Developer Tools; the acceptance scenarios in
`spec.md` executed manually per user story; a 30-day observation for SC-003.

**Target Platform**: Home Assistant OS or Container, one instance. Clients are browsers on
HTTPS (desktop, mobile app, wall tablet).

**Project Type**: single project — configuration and packages, no application server.

**Performance Goals**: talk established < 3 s after answer (SC-001 allows 10 s end-to-end
from ring); video renders < 5 s; unlock failure reported < 5 s (FR-017); session released
< 60 s after client disconnect (SC-005).

**Constraints**:

- Single capture/talk path per intercom — concurrency resolved by refusal (FR-006).
- Browser microphone requires HTTPS; plain HTTP is listen-only and must be labelled (FR-007).
- Media traverses Ring's cloud; no local-only path is available.
- Auto-unlock must survive a restart in the *disabled* state (FR-018) — this is a
  configuration property, not a default, and must be set explicitly.
- Ring exposes the intercom door-open as a **button**, not a `lock`. Every unlock path must
  call the button; a `lock.unlock` against an intercom lock entity does not exist.

**Scale/Scope**: one intercom; one or two doors; up to five named operators; one household.

---

## Constitution Check

*GATE: evaluated before Phase 0 research, and re-evaluated after Phase 1 design.*

| Principle | Gate | Status |
|---|---|---|
| **I. Fail-Closed Physical Safety** | Every unlock path defaults closed; every claimed guardrail has a named test; no unlock from an unattributed trigger | **PASS with conditions** — conditions C1, C2 below |
| **II. Single Source of Truth** | No parallel hand-maintained copies; every config file parses; one owner per fact | **PASS** — `specs/` owns facts, legacy docs frozen, `docs/` regenerated as pointers |
| **III. Testable Requirements** | No unmeasurable acceptance condition; every guardrail has an allow/deny test | **PASS** — 38 FRs, 11 SCs, all falsifiable |
| **IV. Least Capability and Secret Hygiene** | Token in one place; unlock restricted to residents; URL-borne secrets treated as compromised | **PASS with condition C3** |
| **V. Observable and Auditable** | Every attempt recorded with reason; records survive restart; health visible | **PASS with condition C4** |
| **VI. Verified External Dependencies** | Every dependency version-pinned; every behavioural claim marked verified or assumed | **PASS** — see `research.md` |
| **VII. Fewest Moving Parts** | Every component names the requirement it serves | **PASS** — one media component, chosen by model; go2rtc only under Path C |

Privacy and presentation requirements (FR-035–FR-038) are carried in `spec.md` and checked
in `quickstart.md` Q-12, Q-13 and U6-5; they do not add a component.

### Conditions attached to the gate

- **C1** — The kill switch must set `initial: off` explicitly. A bare `input_boolean`
  *restores its previous state* across a restart; the legacy claim that it "defaults to off
  after restart" is false without that option. This is a FR-018 blocker.
- **C2** — Every guardrail must exist as an executable check, not as prose. The legacy
  package implemented neither the manual-unlock cooldown (FR-015) nor a cooldown-blocked
  notification that can actually fire.
- **C3** — Path C places the refresh token in a go2rtc URL. That token must be treated as
  compromised-by-default and rotated if it has ever been pasted into a UI, a chat or a log.
- **C4** — Records must survive restart (FR-013). This requires a recorder configuration that
  does not exclude the relevant entities, which must be verified, not assumed.
- **C5** — The resident view must state what data a ring exposes (FR-036) and must not retain
  visitor media (FR-035). The media components route audio and video through Ring's cloud and
  offer recording hooks; this feature must not enable them, and the recorder must be checked
  for blobs (SC-010).

### Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| One external community component for media (Principle VII pressure) | HA's official integration cannot carry two-way audio for intercoms; a component is the only way to satisfy FR-001 | No simpler alternative exists inside HA — there is no native talk path |
| Two candidate media components instead of one (Path A vs Path B) | The audio handset and the video handset need different components; a single component does not serve both models reliably | A single component would violate FR-034 (refuse video path on audio model) and FR-004 |
| A second door's cooldown timer (cascade) | FR-025 requires per-door cooldown independence | A shared timer blocks the second door for the walking time of the first — the exact bug the legacy plan shipped |

No unjustified complexity. Nothing here needs an application server, a database beyond the HA
recorder, or a custom integration fork.

---

## Project Structure

### Documentation (this feature)

```text
specs/001-ring-intercom-ha/
├── spec.md              # what and why — user stories, FRs, SCs
├── plan.md              # this file
├── research.md          # Phase 0 — every unknown resolved or marked
├── data-model.md        # Phase 1 — entities and their state
├── quickstart.md        # Phase 1 — runnable validation per user story
├── contracts/
│   ├── ha-package.contract.md      # the package's public surface
│   └── entity-naming.contract.md   # entity id rules and the registry
├── tasks.md             # Phase 2 — dependency-ordered checklist
└── analyze.md           # cross-artifact consistency report
```

### Source Code (repository root)

```text
Ring/
├── .specify/
│   └── memory/constitution.md
├── specs/001-ring-intercom-ha/        # as above
├── ha/
│   ├── packages/
│   │   ├── ring_intercom.yaml         # guard policy: helpers, timers, automations
│   │   └── ring_intercom_status.yaml  # status view support (template sensors)
│   ├── dashboards/
│   │   └── intercom.yaml              # resident view + admin view
│   └── scripts/
│       └── unlock_guarded.yaml        # the single unlock entry point
├── docs/
│   ├── README.md                      # index → points at specs/
│   ├── 01-overview.md                 # 3-line summary + link to spec.md
│   ├── 02-model-detection.md          # procedure only, facts from spec
│   ├── 03-guarded-auto-unlock.md      # summary + link to contracts
│   ├── 04-roadmap.md                  # → tasks.md
│   ├── 05-projects.md                 # dependency table → plan.md
│   └── 06-configuration.md            # → contracts/ha-package.contract.md
├── Ring_Intercom_Home_Assistant_Documentation.md   # FROZEN historical record
├── README.md
└── CHANGELOG.md
```

**Structure Decision**: single project. There is no `src/` and no `tests/` tree: the
deliverable is Home Assistant configuration plus specification. Test artifacts are the
acceptance scenarios in `spec.md` and the runnable checks in `quickstart.md`. `docs/` becomes
a set of thin pointers into `specs/` so the two can no longer drift (Principle II).

---

## Phase 0 — Research (see `research.md`)

Unknowns resolved: Ring entity platforms for an intercom; restart semantics of
`input_boolean`; timer state attributes; whether a state trigger fires on an event entity;
the actual release versions and dates of each community project; whether the legacy effort
totals reconcile with their own step tables.

Unknowns that remain and are deliberately marked rather than guessed: the exact refresh-token
rotation contract; whether the SysriX card has a release; the exact go2rtc token requirements
as currently enforced upstream.

## Phase 1 — Design (see `data-model.md`, `contracts/`, `quickstart.md`)

The guard policy is designed as a single evaluation function expressed in HA primitives:
one kill switch, one schedule, one delay, one cooldown timer per door, one script that
performs the unlock, and one automation per door that calls it. Every refusal reason is a
distinct branch that writes a distinct record. There is exactly one code path that opens a
door — `scripts/unlock_guarded.yaml` — and both the manual control and the automatic trigger
call it. That is what makes FR-014, FR-015 and FR-024 implementable at all.

## Phase 2 — Tasks (see `tasks.md`)

Grouped by user story so each story is independently deliverable: US3 (manual unlock) and
US1 (talk) are both P1 and each is a viable first increment; US2 (video), US6 (observability)
follow; US4 (auto-unlock) and US5 (cascade) come last and are gated on the observation period.
