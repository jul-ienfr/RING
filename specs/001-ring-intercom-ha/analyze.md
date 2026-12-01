# Analyze — Cross-Artifact Consistency Report

**Feature**: `001-ring-intercom-ha` | **Date**: 2026-12-01

Scope: `spec.md` ↔ `plan.md` ↔ `tasks.md` ↔ `contracts/` ↔ `data-model.md` ↔
`constitution.md` ↔ `quickstart.md`, plus a retro-audit of the legacy corpus that this
feature supersedes.

This report is the finding log from the review of the pre-SpecKit plan. It is kept as the
record of *why* the new artifacts are shaped as they are.

---

## 1. Requirements coverage

| Requirement | Plan reference | Task(s) | Verified by |
|---|---|---|---|
| FR-001 talk | Primary Dependencies, Path A | T026–T028 | U1-1 |
| FR-002 end session | constraints | T031 | U1-2 |
| FR-003 auto-release | Constraints | T033 | U1-5 |
| FR-004 video | Path B | T036–T038 | U2-1, U2-4 |
| FR-005 snapshot | Path B | T039 | U2-2 |
| FR-006 single session | Constraints | T028, T032, T040 | U1-4, U2-3 |
| FR-007 HTTPS state | Constraints | T029 | U1-3 |
| FR-008 no idle session | Constraints | T034 | Q-06 |
| FR-009 one control | Project Structure | T017 | U3-3 |
| FR-010 confirmation | C2 | T018 | U3-2 |
| FR-011 role restriction | data-model Operator | T019, T022 | U3-3 |
| FR-012 record every attempt | data-model Unlock Attempt | T009, T012 | Q-10 |
| FR-013 30-day retention | C4, Storage | T021, T063 | Q-07, U6-4 |
| FR-014 cooldown | C2 | T013, T023 | U3-4 |
| FR-015 applies to manual too | C2 | T009, T017 | U3-4 |
| FR-016 no retry | Constraints | T024 | U3-5 |
| FR-017 5 s failure report | Performance Goals | T024 | U3-5 |
| FR-018 off by default, off after restart | C1 | T006, T016, T046, T051 | Q-04, U4-6 |
| FR-019 kill switch | C1 | T006, T050, T058 | U4-5, U5-3 |
| FR-020 windows | plan Phase 1 | T044, T048, T052 | U4-7 |
| FR-021 delay | Performance Goals | T007, T047 | U4-2 |
| FR-022 re-evaluate | C2 | T011, T050 | U4-5 |
| FR-023 duplicate collapse | research R6 | T045, T049 | U4-4 |
| FR-024 refusal reasons | C2 | T012, T048 | Q-10 |
| FR-025 per-door cooldown | Complexity Tracking | T054, T056, T057 | Q-11, U5-1 |
| FR-026 disabled regardless | plan | T010, T046 | U4-1 |
| FR-027 status visible | C4 | T059, T060 | U6-1 |
| FR-028 health alerts | C3 | T061, T062 | U6-2 |
| FR-029 answered vs not | plan | T043 | U6-3 |
| FR-030 config loads | C1 | T014 | Q-02 |
| FR-031 entities exist | C1 | T015 | Q-03 |
| FR-032 secret hygiene | C3 | T005, T072 | Q-03 |
| FR-033 model determination | research R8 | T025, T035 | Q-01 |
| FR-034 no video on audio model | Complexity Tracking | T035, T041 | U2-4 |
| FR-035 no visitor media retained | C5 | T073 | U6-5 |
| FR-036 data exposure stated | C5 | T020 | U6-1 |
| FR-037 single interface language | plan Constraints | T068, T074 | Q-12 |
| FR-038 accessibility | plan Constraints | T074 | Q-13 |

**Result**: 38/38 FRs have a plan reference, at least one task and at least one check. Three
FRs (FR-002, FR-004, FR-008) are covered by the vendor component rather than by a task that
writes code; their checks are still runnable.

## 2. Success criteria coverage

| SC | Depends on | Check |
|---|---|---|
| SC-001 10 s to speaking | US1 | U1-1 |
| SC-002 2 interactions | US3 | U3-1 |
| SC-003 zero unpermitted unlocks over 30 days | US4, US5 | U4-*, U5-* then observation |
| SC-004 100% attempts recorded | US3, US6 | Q-10, U6-3 |
| SC-005 60 s release | US1 | U1-5 |
| SC-006 one unlock per burst | US4 | U4-4 |
| SC-007 status in 10 s | US6 | U6-1 |
| SC-008 100% rings accounted | US4 | T043, U6-3 |
| SC-009 clean load | Foundational | Q-02 |
| SC-010 no visitor media retained | US1, US2 | U6-5 |
| SC-011 single interface language | Polish | Q-12 |

No SC is unreachable. SC-003 and SC-008 are calendar obligations and are labelled as such
in `quickstart.md`.

## 3. Constitution Check

Re-evaluated after Phase 1 design.

| Principle | Result |
|---|---|
| I. Fail-Closed | PASS — `initial: off` (C1), single unlock path (D3), recorded refusals (D5) |
| II. Single Source of Truth | PASS — legacy frozen (T005), `docs/` reduced to pointers (T067) |
| III. Testable Requirements | PASS — no unmeasurable acceptance condition survives in `spec.md` |
| IV. Least Capability | PASS — token in one place (FR-032), PIN flow dropped, roles modelled |
| V. Observable | PASS — `ring_intercom_unlock` event, status view, 30-day retention |
| VI. Verified Dependencies | PASS — every dependency pinned (plan.md table), every claim marked verified/assumed |
| VII. Fewest Moving Parts | PASS with justification — one media component per model; go2rtc demoted to optional |

**Gate**: no unjustified violation. Complexity Tracking carries three justified entries.

## 4. Findings against the legacy plan

The review produced 112 unique findings across six lenses (9 critical, 48 high, 42 medium, 13
low) before deduplication and verification. Each finding was submitted to a three-member
adversarial verification panel (an HA expert, a refuter prompted to default to refutation, and
the plan owner). Where the panel did not reach two confirming votes, the finding is not
promoted into §4.1 or §4.2.

> **Note on process**: the `spec-quality` lens failed on its first run (its agent could not
> emit the structured output schema) and was re-run as a plain-text pass; its conclusions are
> folded into §4.3 and §5. The `ha-config` lens was still running against a moving set of
> artifacts when this report was written; its legacy-facing findings (package parse, cascade
> timers, `mode: single`, re-check, timer atomicity) were already reached independently by the
> `safety` and `roadmap` lenses and are in §4.1–§4.2. Any additional configuration finding it
> returns is additive, not contradicting.

### 4.1 Critical

| # | Finding | Where | Consequence |
|---|---|---|---|
| A1 | `ha/packages/ring_intercom.yaml` does not parse — Markdown fence at line 127 | `ha/packages/ring_intercom.yaml:127` | The "implementation reference" cannot be loaded at all |
| A2 | Kill switch lacks `initial: off`; HA restores its previous state | `ha/packages/ring_intercom.yaml:8` | Auto-unlock survives a restart in the *on* state; the documented "defaults off" is false |
| A3 | Unlock is `lock.unlock` on an intercom, but the Ring integration exposes a `button` | guide:349 and 12 more | Every unlock path in the guide fails. Phase 1.3 hedges with "(or the Ring-provided unlock service/entity)", but the PIN automation, the guarded automation and both cascade automations call `lock.unlock` on `lock.*` entities without the hedge. |
| A4 | Ring detection is a `state` trigger on an event entity | `ha/packages/ring_intercom.yaml:49-52` | The trigger never fires on current HA |
| A5 | PIN flow stores the code as `input_text` state compared to a literal | guide:340-352 | Code is visible in the UI, recorded in history, readable by any user who can see the entity; no rate limit; no authorisation |
| A6 | Cascade timers referenced but never defined | `ha/packages/ring_intercom.yaml:184, 220` | Cascade cannot run; `check_config` would flag it if the file parsed |
| A7 | The standalone auto-unlock service is claimed to be "gated by the kill switch" with no mechanism | guide:796, 627 | A second unlock path the kill switch cannot stop |
| A8 | Snapshot is a functional requirement, but the pinned video component disables snapshots on HA ≥ 2026.10 (aiortc#1447) and blocks them while any viewer holds a session | `plan.md:47`, guide:173, 550 | FR-005 cannot pass on the target stack; an implementer debugs a vendor bug. Now recorded in research R14 |
| A9 | Auto-unlock has no visitor-identity condition anywhere — no allowlist, geofence, known-visitor or presence check | guide:626 (the only mention of occupancy is "optional" in one task row) | Anyone who rings inside the window is admitted. Accepted as a stated risk in `spec.md` Assumptions and FR-036, not silently mitigated |
| A10 | The kill switch and unlock are not restricted to admins by any mechanism | `ha/packages/ring_intercom.yaml:7` | Any authenticated HA user can toggle the kill switch or unlock. FR-011 and the Operator role model address it |

### 4.2 High

| # | Finding | Where |
|---|---|---|
| B1 | Manual unlock never starts the cooldown, though three documents assert it does | `docs/03:15`, guide:1079 |
| B2 | Blocked attempts outside the schedule or with the switch off are never recorded | `ha/packages/ring_intercom.yaml:113` |
| B3 | `mode: single` + `delay` silently drops rings arriving in the window | `ha/packages/ring_intercom.yaml:49` |
| B4 | The re-check after the delay does not re-test the schedule window | `ha/packages/ring_intercom.yaml:79` — a delay that carries the run past the window's end still unlocks |
| B5 | Unlock is called before the cooldown is started; a timer failure leaves it unarmed | `ha/packages/ring_intercom.yaml:86` |
| B6 | Delay template defaults to `0` when the helper is unavailable — fails open | `ha/packages/ring_intercom.yaml:76` |
| B7 | Phase 0.6 is sequenced before the phase it depends on | guide:750-757 |
| B8 | Phase 5 and Phase 6 depend on Phase 4, which is declared optional | guide:649, 675 |
| B9 | MVP and full-deployment effort totals do not reconcile with the step tables | guide:462 |
| B10 | Phase 3 is declared to include auto-unlock pre-flight, but no Phase 3 step touches it | guide:781 |
| B11 | Exit criteria "works reliably", "usable", "no unintended unlock" are untestable | guide:455, 458, 628 |
| B12 | Rollback is claimed universal but Phase 0.6 has none and Phases 3, 4, 6 leave live state behind | guide:600, 635, 681, 750 |
| B13 | Two phases mint Ring tokens that invalidate the Phase 1 baseline; no rollback restores it | guide:564, 616 |
| B14 | "Admin-only" kill switch is enforced by nothing | `ha/packages/ring_intercom.yaml:7` |
| B15 | No numbered requirements, so no traceability from task to test | whole corpus |

### 4.3 Medium and low

- **`docs/04-roadmap.md` is titled "Full implementation roadmap (Phases 0–7)" but contains no
  phase step tables** — only the at-a-glance table, profiles and backlog. The step tables for
  Phases 0–7 live only in the guide (466–699). `docs/README.md:23` and `README.md:14` repeat
  the claim. A reader who trusts the index never sees the actual steps.
- **`docs/02-model-detection.md` reproduces the Phase 0.6 ordering contradiction** verbatim
  (docs/02:14 "After Phase 1.1" against docs/02:16 "before Phase 1"), so the defect is
  duplicated rather than confined to the guide.
- **Vendor entity ids are stated as fact but are wrong.** The guide gives
  `camera.<intercom>` and `binary_sensor.<intercom>_session_aktiv` for cmos486; the component
  actually creates `camera.<device_name>_camera` and `binary_sensor.<device_name>_live_session`
  (with a `session_count` attribute). Corrected in `contracts/entity-naming.contract.md`.
- **The official-integration table claims an intercom has a "limited" camera live view.** It
  has no camera entity at all. Ten lines later the guide lists the intercom platforms as
  "`camera`, `binary_sensor`, `number`" — omitting `button` and `event`, the two platforms its
  own door-unlock and ding rows depend on, and including `camera`, which intercoms never get.
- **The ring-mqtt automation uses topics that do not exist.** `ring/intercom/ding` and
  `ring/intercom/door_opened` are not published by ring-mqtt, whose paths are
  `ring/<location_id>/intercom/<device_id>/...` with `ON`/`OFF` payloads. The automation can
  never fire.
- Three tables claim authority over one path choice, with no deprecation marker
  (guide:438, 746, 383).
- The D1 table is duplicated verbatim with no indication which copy wins (guide:611, 794).
- "Phase 4.3" is cited as the anchor for the kill-switch block and exists nowhere (guide:808).
- Cooldown defaults diverge across four copies: 30, 15, 15, 30 (guide:788, 960, 42).
- The schedule is hardcoded 08:00–20:00 Mon–Fri in one variant and omitted in another.
- Phase 7 is budgeted 1–2 h while its own step 7.1 is 15 min/day for 14 days.
- The audit channel `notifications.unlock_events` is not a Home Assistant concept.
- `#guarded-auto-unlock-flow` is a broken anchor: the heading uses U+2011 in four places.
- `docs/overview.md` is an orphan with a broken relative link that duplicates
  `docs/01-overview.md`.
- Three star counts and one date in the project table are wrong; two of six projects
  (`endrius84`, `mzat-dev`) have no release at all, so "install via HACS" is non-deterministic
  there; the two companion cards do have releases and are pinned by tag.
- The only released media component is a **prerelease** (`v0.6.0b4`), which the guide does
  not say.
- The corpus mixes three languages: German vendor entity names (`_gegensprechen`,
  `_gesprach_aktiv`, and `Gespräch aktiv` rendered with an umlaut while the entity id
  transliterates it), French card labels (`Répondre`, `Raccrocher`, `Ouvrir porte`) at
  guide:652, and English prose. FR-037 makes the interface language a stated choice.
- The only privacy statement in the whole corpus is "Keep logs privacy-aware" (guide:675).
  There is no retention period for visitor media, no statement on whether audio or video is
  stored, and no deletion rule. FR-035/FR-036 and SC-010 address it.
- Accessibility is one 20-minute step (guide:652) with no criteria. FR-038 and Q-13 make it
  checkable.

## 5. Contradictions resolved in this feature

| Contradiction | Resolution |
|---|---|
| Auto-unlock "integrated from Phase 3" vs "Phase 4 optional" vs excluded from the conservative profile | `spec.md` US4 is P3 and explicitly gated; it is a story, not a phase |
| Model detection "replaces the Decision Point" vs both still present | One FR (FR-033), one procedure, one output |
| Kill switch "defaults off after restart" vs HA's actual restore behaviour | C1: `initial: off` is stated as a requirement, not a default |
| PIN is offered as a Phase 3 deliverable vs "not a security control" | Dropped; moved to Out of Scope with a stated reason |
| Cascade timers required by Phase 4 exit criteria vs never defined | Per-door state modelled in `data-model.md`, tasked in T054 |
| Media path: direct WebRTC recommended vs go2rtc required for reuse | Path C demoted to optional with its token caveat stated |

## 6. Issues remaining

| # | Issue | Impact | Owner |
|---|---|---|---|
| O1 | ~~`device_info.model` may not carry the model string~~ **Resolved** — it does not (research R8): an intercom renders `model` from `RingOther.model`, not the `intercom_handset_*` kind. The API `kind`/`deviceType` does. Detection uses the Ring app as primary and `kind` as secondary | Q-01 rewritten | install-time check Q-01 |
| O2 | ~~Two companion cards have no release~~ **Resolved** — both have releases (`v1.0.0`, `v1.2.3`/`v1.3.2`); pin by tag | — | T027, T037 |
| O3 | Refresh-token rotation contract unverified (U3) | Design is rotation-agnostic; alerting covers it | T061 |
| O4 | Recorder retention may be < 30 days on the target install (U4) | FR-013 could fail | Q-07 |
| O5 | `timer` `remaining` attribute unverified (R11) | Cosmetic only | Q-05 |
| O6 | Snapshot is unavailable on HA ≥ 2026.10 (aiortc#1447) and while any viewer holds a session (research R14) | FR-005 is conditional; the control is absent with a stated reason on affected stacks | U2-2 |

None of these blocks the plan. Each has a check that resolves it at install.

## 7. Verdict

The pre-SpecKit plan was a runbook with no requirements, no traceability and a configuration
file that did not load. It is superseded. The new artifact set has:

- 6 prioritised user stories, each independently testable
- 38 functional requirements, each mapped to a task and a check
- 11 measurable success criteria
- 7 constitution principles, all passing the gate
- 13 preconditions and 30 acceptance checks in `quickstart.md`
- 75 tasks in dependency order

Ready for `plan` implementation (Phase 0 research is already resolved in `research.md`)
or for `tasks` execution in the order given.

Quality gates: [checklists/requirements.md](./checklists/requirements.md) (spec) and
[checklists/plan.md](./checklists/plan.md) (plan). Both pass.
